// 01-motor-bts7960: one IBT-2 (BTS7960) module + the small gear motor, driven like the
// ArduPilot motor layer will drive it: 20 kHz PWM, ramps, a gap when reversing, run timeout,
// soft and hard stop, and both IS current-sense outputs read through the cape's divider
// (820 R / 220 R, 2.2 uF, 2 x 1N4148 clamp).  Board: Arduino Uno / Nano (ATmega328P, 5 V).
//
// Pins: D9 = RPWM (IBT-2 pin 1), D10 = LPWM (pin 2), D7 = R_EN + L_EN (pins 3 + 4),
//       A0 = R_IS node (after R10A/R10B), A1 = L_IS node (after R11A/R11B),
//       D3 = DRV_ARM: 500 Hz square wave while the outputs are enabled (feeds experiment 02).
#include <Arduino.h>

const uint8_t PIN_RPWM = 9, PIN_LPWM = 10, PIN_EN = 7, PIN_ARM = 3;
uint16_t TOP = 400;                       // 16 MHz / (2 * 400) = 20 kHz, phase correct ('hz' changes it)

float capPct = 70.0f;                     // duty limit: 70 % for the 5 V test motor on 9 V (BENCH firmware uses 25)
float rampPctPerS = 100.0f;               // 0 -> 100 % in 1 s
uint32_t runMs = 5000;                    // a drive command lasts this long, then soft stop
uint16_t gapMs = 100;                     // both PWM low before the direction changes
float rModule = 10000.0f;                 // IBT-2's own IS resistor (BUILD-ORDER M1: 1 k or 10 k)
const float K_ILIS = 8500.0f;             // BTS7960 IS ratio (typical)

float target = 0, duty = 0;               // signed percent
bool enabled = false, printOn = true;
uint32_t lastCmd = 0, gapUntil = 0, idleSince = 0;

void setPwm(float d) {
  uint16_t v = (uint16_t)(fabs(d) * (float)TOP / 100.0f + 0.5f);
  if (d > 0) { OCR1B = 0; OCR1A = v; }
  else if (d < 0) { OCR1A = 0; OCR1B = v; }
  else { OCR1A = 0; OCR1B = 0; }
}

// PWM frequency: 20000 normally; 'hz 1' makes the pulses visible on a multimeter or an LED
void setHz(float f) {
  static const uint16_t div[] = {1, 8, 64, 256, 1024};
  f = constrain(f, 0.2f, 20000.0f);
  uint8_t k = 0; uint32_t top;
  while ((top = (uint32_t)(8000000.0f / (div[k] * f) + 0.5f)) > 65535 && k < 4) k++;
  OCR1A = 0; OCR1B = 0;
  TCCR1B = _BV(WGM13) | (k + 1);          // CS12:0 = 1..5 -> /1 /8 /64 /256 /1024
  TOP = (uint16_t)min(top, (uint32_t)65535); ICR1 = TOP; TCNT1 = 0;
  Serial.print(F("PWM ")); Serial.print(8000000.0f / ((float)div[k] * TOP), 2); Serial.println(F(" Hz"));
}

void enable(bool on) {
  if (on == enabled) return;
  enabled = on;
  digitalWrite(PIN_EN, on);
  if (on) tone(PIN_ARM, 500); else { noTone(PIN_ARM); digitalWrite(PIN_ARM, LOW); }
}

void hardStop() {
  target = duty = 0; setPwm(0); enable(false);
  Serial.println(F("HARD STOP: EN low, PWM low, DRV_ARM stopped"));
}

float isAmps(int pin, float *mv) {
  long acc = 0;
  for (uint8_t i = 0; i < 16; i++) acc += analogRead(pin);
  float vNode = acc / 16.0f * 1.1f / 1023.0f;           // INTERNAL 1.1 V reference
  float req = 1040.0f * rModule / (1040.0f + rModule);  // (820 + 220) || module resistor
  float iIs = vNode * (1040.0f / 220.0f) / req;
  *mv = vNode * 1000.0f;
  return iIs * K_ILIS;
}

void status() {
  float mvR, mvL;
  float aR = isAmps(A0, &mvR), aL = isAmps(A1, &mvL);
  Serial.print(F("duty=")); Serial.print(duty, 1);
  Serial.print(F(" tgt=")); Serial.print(target, 0);
  Serial.print(F(" en=")); Serial.print(enabled);
  Serial.print(F(" isR=")); Serial.print(mvR, 0); Serial.print(F("mV/")); Serial.print(aR, 2);
  Serial.print(F("A isL=")); Serial.print(mvL, 0); Serial.print(F("mV/")); Serial.print(aL, 2);
  Serial.println(F("A"));
}

void help() {
  Serial.println(F("d <-100..100>  drive (signed %, clipped to cap, lasts 'run' ms)\n"
                   "s              soft stop (ramp down)\n"
                   "x              hard stop (EN low at once)\n"
                   "cap <pct>      duty limit (default 70)\n"
                   "ramp <pct/s>   ramp rate (default 100)\n"
                   "run <ms>       run timeout per command (default 5000)\n"
                   "hz <f>         PWM frequency, 0.2..20000 (default 20000; 'hz 1' = visible pulses)\n"
                   "rmod <ohm>     IBT-2 IS resistor, 1000 or 10000 (M1)\n"
                   "sweep          0 -> +cap -> 0 -> -cap -> 0 in 5 % steps, prints the current\n"
                   "p              status print on/off"));
}

void tick() {                              // every 10 ms
  uint32_t now = millis();
  if (target != 0 && now - lastCmd > runMs) { target = 0; Serial.println(F("run timeout -> soft stop")); }
  float t = constrain(target, -capPct, capPct);
  if (now < gapUntil) return;              // reversing gap: both PWM low
  if (duty != 0 && t != 0 && (duty > 0) != (t > 0)) t = 0;   // go through 0 first
  float step = rampPctPerS * 0.01f;
  float prev = duty;
  if (duty < t) duty = min(duty + step, t); else if (duty > t) duty = max(duty - step, t);
  if (prev != 0 && duty == 0 && target != 0) gapUntil = now + gapMs;
  if (duty != 0 || target != 0) { enable(true); idleSince = now; }
  setPwm(duty);
  // stopped: keep EN high (both low sides on = motor shorted, dynamic brake) for 0.5 s, then coast
  if (duty == 0 && target == 0 && enabled && now - idleSince > 500) enable(false);
}

void sweep() {
  Serial.println(F("sweep: duty mV_R A_R mV_L A_L (1 s per step)"));
  for (int dir = 1; dir >= -1; dir -= 2) {
    for (int k = 0; k <= 2 * (int)(capPct / 5); k++) {
      int lvl = k <= capPct / 5 ? k * 5 : (2 * (int)(capPct / 5) - k) * 5;
      target = dir * lvl; lastCmd = millis();
      uint32_t t0 = millis();
      while (millis() - t0 < 1000) { tick(); delay(10); }
      float mvR, mvL; float aR = isAmps(A0, &mvR), aL = isAmps(A1, &mvL);
      Serial.print(duty, 0); Serial.print(' '); Serial.print(mvR, 0); Serial.print(' ');
      Serial.print(aR, 2); Serial.print(' '); Serial.print(mvL, 0); Serial.print(' ');
      Serial.println(aL, 2);
      if (Serial.available()) { hardStop(); return; }   // any key aborts
    }
  }
  target = 0;
}

void command(char *line) {
  char *cmd = strtok(line, " \t"), *arg = strtok(NULL, " \t");
  if (!cmd) return;
  float v = arg ? atof(arg) : 0;
  if (!strcmp(cmd, "d") && arg) { target = constrain(v, -100, 100); lastCmd = millis(); }
  else if (!strcmp(cmd, "s")) target = 0;
  else if (!strcmp(cmd, "x")) hardStop();
  else if (!strcmp(cmd, "cap") && arg) { capPct = constrain(v, 0, 100); if (capPct > 25) Serial.println(F("WARNING: cap above 25 %")); }
  else if (!strcmp(cmd, "ramp") && arg) rampPctPerS = constrain(v, 1, 1000);
  else if (!strcmp(cmd, "run") && arg) runMs = (uint32_t)v;
  else if (!strcmp(cmd, "rmod") && arg) rModule = v;
  else if (!strcmp(cmd, "hz") && arg) { target = duty = 0; setPwm(0); setHz(v); }
  else if (!strcmp(cmd, "sweep")) sweep();
  else if (!strcmp(cmd, "p")) printOn = !printOn;
  else help();
}

void setup() {
  pinMode(PIN_EN, OUTPUT); digitalWrite(PIN_EN, LOW);
  pinMode(PIN_ARM, OUTPUT); digitalWrite(PIN_ARM, LOW);
  pinMode(PIN_RPWM, OUTPUT); pinMode(PIN_LPWM, OUTPUT);
  TCCR1A = _BV(COM1A1) | _BV(COM1B1) | _BV(WGM11);  // mode 10: phase correct, TOP = ICR1
  TCCR1B = _BV(WGM13) | _BV(CS10);                  // no prescaler
  ICR1 = TOP; OCR1A = 0; OCR1B = 0;
  analogReference(INTERNAL);
  Serial.begin(115200);
  Serial.println(F("01-motor-bts7960 ready, outputs off. 'help' for commands."));
}

void loop() {
  static char buf[32]; static uint8_t n = 0;
  static uint32_t lastTick = 0, lastPrint = 0;
  while (Serial.available()) {
    char c = Serial.read();
    if (c == '\r' || c == '\n') { buf[n] = 0; if (n) command(buf); n = 0; }
    else if (n < sizeof(buf) - 1) buf[n++] = c;
  }
  uint32_t now = millis();
  if (now - lastTick >= 10) { lastTick = now; tick(); }
  if (printOn && (enabled || duty != 0) && now - lastPrint >= 200) { lastPrint = now; status(); }
}
