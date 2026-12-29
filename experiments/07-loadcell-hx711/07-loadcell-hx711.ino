// 07-loadcell-hx711: two HX711 boards on one shared SCK, as in the joystick (chariot-firmware joystick/ uses
// the same pins on the ESP32-C3).  Raw counts, sample rate (80 SPS with RATE high, 10 SPS with
// RATE low), noise, tare and a one-weight scale per cell.  Board: ESP32-C3 or Uno / Nano.
#include <Arduino.h>

#if defined(ARDUINO_ARCH_ESP32)
const int SCK_ = 4, DT_A = 5, DT_B = 10;      // = chariot-firmware joystick/main/board.h
#else
const int SCK_ = 4, DT_A = 5, DT_B = 6;
#endif

// Serial.print chain that works on AVR too (its printf has no %f)
template <typename T> void out(T v) { Serial.print(v); }
template <typename T, typename... R> void out(T v, R... r) { Serial.print(v); out(r...); }

long offset[2] = {0, 0};
float scale[2] = {0, 0};                      // counts per gram (0 = not calibrated)

// both chips ready -> clock 25 pulses (channel A, gain 128), read both DOUT lines together
bool readBoth(long v[2], uint32_t timeoutMs = 200) {
  uint32_t t0 = millis();
  while (digitalRead(DT_A) || digitalRead(DT_B)) if (millis() - t0 > timeoutMs) return false;
  long a = 0, b = 0;
  noInterrupts();
  for (int i = 0; i < 24; i++) {
    digitalWrite(SCK_, HIGH); delayMicroseconds(1);
    a = (a << 1) | digitalRead(DT_A); b = (b << 1) | digitalRead(DT_B);
    digitalWrite(SCK_, LOW); delayMicroseconds(1);
  }
  digitalWrite(SCK_, HIGH); delayMicroseconds(1); digitalWrite(SCK_, LOW);   // 25th: gain 128
  interrupts();
  if (a & 0x800000) a |= ~0xFFFFFFL;
  if (b & 0x800000) b |= ~0xFFFFFFL;
  v[0] = a; v[1] = b;
  return true;
}

void stats(uint32_t ms, double mean[2], double sd[2], uint32_t *n) {
  double s[2] = {0, 0}, q[2] = {0, 0}; *n = 0; long v[2];
  uint32_t t0 = millis();
  while (millis() - t0 < ms) {
    if (!readBoth(v)) { Serial.println(F("timeout: a DOUT stays high (wiring / power / one board missing)")); return; }
    for (int c = 0; c < 2; c++) { s[c] += v[c]; q[c] += (double)v[c] * v[c]; }
    (*n)++;
  }
  for (int c = 0; c < 2; c++) { mean[c] = s[c] / *n; sd[c] = sqrt(q[c] / *n - mean[c] * mean[c]); }
}

void setup() {
  pinMode(SCK_, OUTPUT); digitalWrite(SCK_, LOW);
  pinMode(DT_A, INPUT_PULLUP); pinMode(DT_B, INPUT_PULLUP);
  Serial.begin(115200); delay(1500);
  Serial.println(F("07-loadcell-hx711: 'r' 1 s raw stats, 't' tare, 'k<a|b> <grams>' scale with a weight, 's' stream (any key stops)"));
}

void loop() {
  if (!Serial.available()) return;
  char c = Serial.read();
  double m[2], sd[2]; uint32_t n;
  if (c == 'r') {
    stats(1000, m, sd, &n);
    out(F("rate "), n, F(" SPS | A raw "), (long)m[0], F(" sd "), (long)sd[0], F(" | B raw "), (long)m[1], F(" sd "), (long)sd[1], '\n');
  } else if (c == 't') {
    stats(2000, m, sd, &n); offset[0] = (long)m[0]; offset[1] = (long)m[1];
    out(F("tare: A "), offset[0], F("  B "), offset[1], '\n');
  } else if (c == 'k') {
    while (!Serial.available()) {}
    int ch = Serial.read() == 'b' ? 1 : 0;
    float g = Serial.parseFloat();
    stats(2000, m, sd, &n);
    if (g > 0) scale[ch] = (m[ch] - offset[ch]) / g;
    out(F("cell "), (char)('A' + ch), F(": "), scale[ch], F(" counts/g (noise "), scale[ch] ? sd[ch] / fabs(scale[ch]) : 0.0, F(" g)\n"));
  } else if (c == 's') {
    long v[2];
    while (!Serial.available()) {
      for (int i = 0; i < 8; i++) readBoth(v);       // 10 lines/s at 80 SPS
      float ga = scale[0] ? (v[0] - offset[0]) / scale[0] : v[0] - offset[0];
      float gb = scale[1] ? (v[1] - offset[1]) / scale[1] : v[1] - offset[1];
      out(F("A "), ga, F("  B "), gb, (scale[0] && scale[1]) ? F(" g\n") : F(" counts\n"));
    }
    while (Serial.available()) Serial.read();
  }
}
