// 02-gated-drive: automatic test of the cape's level shifter U1 (SN74AHCT541N) gated by the
// dead-man U3 (CD74HCT123E, 100 k / 220 nF = about 10 ms), with the pull-down networks RN1
// (inputs) and RN2 (outputs).  Board: Arduino Uno / Nano.  The Uno plays the AI-64: it drives
// the 8 inputs and DRV_ARM, and reads back the 8 outputs and OE#.
//
// Pins: D4..D11 -> U1 A1..A8 (pins 2..9)       D3 -> U3 pin 2 (1B = DRV_ARM)
//       U1 Y1..Y6 (pins 18..13) -> A0..A5      D2 <- OE_N (U3 pin 4 = U1 pins 1 + 19)
//       U1 Y7 (pin 12) -> D12, Y8 (pin 11) -> D13
#include <Arduino.h>

const uint8_t A_PIN[8] = {4, 5, 6, 7, 8, 9, 10, 11};
const uint8_t Y_PIN[8] = {A0, A1, A2, A3, A4, A5, 12, 13};
const char *NAME[8] = {"PWM_L_FWD", "PWM_L_REV", "EN_L", "PWM_R_FWD", "PWM_R_REV", "EN_R",
                       "BRAKE_L", "BRAKE_R"};
const uint8_t PIN_ARM = 3, PIN_OE = 2;
uint8_t fails = 0;

void check(bool ok, const __FlashStringHelper *what) {
  Serial.print(ok ? F("PASS  ") : F("FAIL  ")); Serial.println(what);
  if (!ok) fails++;
}

uint8_t readY() {
  uint8_t m = 0;
  for (uint8_t i = 0; i < 8; i++) if (digitalRead(Y_PIN[i])) m |= 1 << i;
  return m;
}

void inputsHiZ() { for (uint8_t i = 0; i < 8; i++) pinMode(A_PIN[i], INPUT); }

void writeA(uint8_t m) {
  for (uint8_t i = 0; i < 8; i++) { pinMode(A_PIN[i], OUTPUT); digitalWrite(A_PIN[i], (m >> i) & 1); }
}

// toggle DRV_ARM at f Hz for ms milliseconds; returns false if OE# went high at any sample
bool toggleFor(float f, uint32_t ms, bool checkY = false, uint8_t aMask = 0) {
  pinMode(PIN_ARM, OUTPUT);
  uint32_t half = (uint32_t)(500000.0f / f), t0 = micros(), last = t0;
  bool level = false, held = true, warm = false;
  while (micros() - t0 < ms * 1000UL) {
    uint32_t now = micros();
    if (now - last >= half) { last += half; level = !level; digitalWrite(PIN_ARM, level); }
    if (now - t0 > 30000UL) {                       // after the first 30 ms
      warm = true;
      if (digitalRead(PIN_OE)) held = false;
      if (checkY && readY() != aMask) held = false;
    }
  }
  return held && warm;
}

// stop toggling (ARM left at 'level'); returns microseconds until OE# goes high (0 = never)
uint32_t timeout(bool level) {
  digitalWrite(PIN_ARM, level);
  uint32_t t0 = micros();
  while (micros() - t0 < 50000UL) if (digitalRead(PIN_OE)) return micros() - t0;
  return 0;
}

void selftest() {
  fails = 0;
  Serial.println(F("--- 02 self-test ---"));
  // 1. Uno pins floating = AI-64 booting: RN1 pulls the inputs, R1 pulls DRV_ARM, RN2 the outputs
  inputsHiZ(); pinMode(PIN_ARM, INPUT); delay(30);
  check(digitalRead(PIN_OE) == HIGH, F("1 floating inputs: OE# high (outputs disabled)"));
  check(readY() == 0, F("1 floating inputs: all 8 outputs low"));
  // 2. all inputs high, DRV_ARM low: still disabled
  writeA(0xFF); pinMode(PIN_ARM, OUTPUT); digitalWrite(PIN_ARM, LOW); delay(30);
  check(readY() == 0, F("2 inputs high, DRV_ARM low: outputs low"));
  // 3. DRV_ARM stuck high (a hung core with the pin set): disabled after the timeout
  digitalWrite(PIN_ARM, HIGH); delay(30);
  check(digitalRead(PIN_OE) == HIGH && readY() == 0, F("3 DRV_ARM stuck high: outputs low"));
  digitalWrite(PIN_ARM, LOW);
  // 4. DRV_ARM toggling at 500 Hz: each output follows its input (walking one, walking zero)
  bool ok = true;
  for (uint8_t i = 0; i < 8 && ok; i++) {
    uint8_t m = 1 << i;
    writeA(m);
    if (!toggleFor(500, 60, true, m)) { ok = false; Serial.print(F("      channel ")); Serial.println(NAME[i]); }
    writeA(~m);
    if (ok && !toggleFor(500, 60, true, (uint8_t)~m)) { ok = false; Serial.print(F("      channel ")); Serial.println(NAME[i]); }
  }
  check(ok, F("4 armed at 500 Hz: every output follows its input"));
  // 5. floating inputs while armed: RN1 keeps them low
  inputsHiZ();
  check(toggleFor(500, 60, true, 0), F("5 armed, inputs floating: outputs low"));
  // 6. dead-man timeout, stopped low and stopped high
  writeA(0xFF);
  for (uint8_t lvl = 0; lvl < 2; lvl++) {
    toggleFor(500, 60);
    uint32_t us = timeout(lvl);
    delay(1);
    Serial.print(F("      stopped ")); Serial.print(lvl ? F("high") : F("low"));
    Serial.print(F(": OE# high after ")); Serial.print(us / 1000.0, 2); Serial.println(F(" ms"));
    bool inWin = us > 6000 && us < 14000 && readY() == 0;
    if (lvl) check(inWin, F("6b timeout 6-14 ms (stopped high), outputs low"));
    else check(inWin, F("6a timeout 6-14 ms (stopped low), outputs low"));
  }
  // 7. slowest toggle rate that keeps the outputs on
  float lowest = 0;
  const float fs[] = {300, 200, 150, 120, 100, 80, 60};
  for (float f : fs) { if (toggleFor(f, 300)) lowest = f; else break; }
  digitalWrite(PIN_ARM, LOW);
  Serial.print(F("      lowest toggle rate that holds: ")); Serial.print(lowest, 0); Serial.println(F(" Hz"));
  check(lowest > 0 && lowest <= 150, F("7 holds at >= 150 Hz, firmware uses 500 Hz"));
  writeA(0); delay(20);
  Serial.print(F("--- ")); Serial.print(fails); Serial.println(F(" failure(s) ---"));
}

void setup() {
  pinMode(PIN_OE, INPUT);
  for (uint8_t i = 0; i < 8; i++) pinMode(Y_PIN[i], INPUT);
  inputsHiZ(); pinMode(PIN_ARM, INPUT);
  Serial.begin(115200);
  Serial.println(F("02-gated-drive: 't' = self-test, 'a' = arm 500 Hz until a key, 'm <hex>' = input mask"));
}

void loop() {
  if (!Serial.available()) return;
  char c = Serial.read();
  if (c == 't') selftest();
  else if (c == 'm') { uint8_t m = (uint8_t)strtoul(Serial.readStringUntil('\n').c_str(), nullptr, 16); writeA(m); Serial.print(F("inputs = 0x")); Serial.println(m, HEX); }
  else if (c == 'a') {
    while (Serial.available()) Serial.read();
    Serial.println(F("armed (500 Hz on DRV_ARM); any key stops"));
    pinMode(PIN_ARM, OUTPUT);
    while (!Serial.available()) { digitalWrite(PIN_ARM, HIGH); delayMicroseconds(1000); digitalWrite(PIN_ARM, LOW); delayMicroseconds(1000); }
    while (Serial.available()) Serial.read();
    Serial.print(F("stopped; outputs = 0x")); delay(20); Serial.println(readY(), HEX);
  }
}
