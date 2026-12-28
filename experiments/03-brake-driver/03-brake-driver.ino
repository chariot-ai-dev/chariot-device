// 03-brake-driver: the cape's high-side brake switch: 2N3904 (Q4) pulls the gate of the
// IRF9540N P-MOSFET (Q1) to half of VBRK through R26 / R24; UF4007 (D3) catches the coil's
// flyback.  Board: Arduino Uno / Nano.  BRAKE output high = MOSFET on = brake RELEASED.
//
// Pins: D8 -> R4 10 k -> Q4 base (stands in for U1 Y7 = BRK_L_5V)
//       A2 <- BRK_L_SW through 56 k / 10 k (switched side, optional readback)
//       A3 <- VBRK through 56 k / 10 k (supply, optional readback)
#include <Arduino.h>

const uint8_t PIN_BRK = 8;
const float DIV = (56.0f + 10.0f) / 10.0f;   // readback dividers

float volts(uint8_t pin) {
  long a = 0;
  for (uint8_t i = 0; i < 8; i++) a += analogRead(pin);
  return a / 8.0f * 5.0f / 1023.0f * DIV;
}

void report() {
  float vb = volts(A3), vs = volts(A2);
  Serial.print(F("brake=")); Serial.print(digitalRead(PIN_BRK) ? F("RELEASED") : F("applied"));
  Serial.print(F("  VBRK=")); Serial.print(vb, 1);
  Serial.print(F(" V  BRK_SW=")); Serial.print(vs, 1);
  Serial.print(F(" V  drop=")); Serial.print(vb - vs, 2); Serial.println(F(" V"));
}

void setup() {
  pinMode(PIN_BRK, OUTPUT); digitalWrite(PIN_BRK, LOW);
  Serial.begin(115200);
  Serial.println(F("03-brake-driver: 'r' release, 'a' apply, 'p <ms>' release pulse, 'c <n>' n cycles 1 s, 's' status"));
  report();
}

void loop() {
  if (!Serial.available()) return;
  char c = Serial.read();
  long n = (c == 'p' || c == 'c') ? Serial.parseInt() : 0;
  if (c == 'r') { digitalWrite(PIN_BRK, HIGH); delay(50); report(); }
  else if (c == 'a') { digitalWrite(PIN_BRK, LOW); delay(50); report(); }
  else if (c == 'p') { digitalWrite(PIN_BRK, HIGH); delay(n); report(); digitalWrite(PIN_BRK, LOW); delay(20); report(); }
  else if (c == 'c') {
    for (long i = 0; i < n && !Serial.available(); i++) {
      digitalWrite(PIN_BRK, HIGH); delay(500); report(); digitalWrite(PIN_BRK, LOW); delay(500);
    }
    report();
  }
  else if (c == 's') report();
}
