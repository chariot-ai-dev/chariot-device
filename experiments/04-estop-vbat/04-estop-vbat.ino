// 04-estop-vbat: e-stop sense through the PC817 optocoupler (U2, R6, D5, R7, C4) and the two
// 180 k / 10 k voltage dividers (battery R20/R21/C20, motor bus R22/R23/C21).
// Board: Arduino Uno / Nano.
//
// Pins: D2 <- ESTOP_SENSE (U2 pin 4; R7 10 k pull-up, to the Uno 5V here, 3V3 on the cape)
//       A0 <- VBAT_SENSE node, A1 <- VMOT_SENSE node
// ESTOP_SENSE high = e-stop pressed (VBRK gone, opto dark) = arming refused.
#include <Arduino.h>

const uint8_t PIN_ESTOP = 2;
const float K = (180.0f + 10.0f) / 10.0f;          // divider ratio 19
const float VREF = 5.0f;                           // measure the Uno's 5V pin and put it here
volatile uint32_t edgeUs = 0; volatile uint16_t edges = 0;

void onEdge() { edgeUs = micros(); edges++; }

float node(uint8_t pin) {
  long a = 0;
  for (uint8_t i = 0; i < 16; i++) a += analogRead(pin);
  return a / 16.0f * VREF / 1023.0f;
}

void setup() {
  pinMode(PIN_ESTOP, INPUT);
  attachInterrupt(digitalPinToInterrupt(PIN_ESTOP), onEdge, CHANGE);
  Serial.begin(115200);
  Serial.println(F("04-estop-vbat: prints 5 x per second; edges counted between prints"));
}

void loop() {
  static bool last = digitalRead(PIN_ESTOP);
  bool now = digitalRead(PIN_ESTOP);
  if (now != last) {
    Serial.print(now ? F(">>> E-STOP (sense high, arming refused)") : F(">>> released (sense low)"));
    Serial.print(F("  t=")); Serial.print(edgeUs / 1000.0, 1); Serial.println(F(" ms"));
    last = now;
  }
  static uint32_t lp = 0;
  if (millis() - lp >= 200) {
    lp = millis();
    noInterrupts(); uint16_t e = edges; edges = 0; interrupts();
    float vb = node(A0), vm = node(A1);
    Serial.print(F("sense=")); Serial.print(now ? F("HIGH") : F("low "));
    Serial.print(F(" edges=")); Serial.print(e);
    Serial.print(F("  VBAT node=")); Serial.print(vb, 3); Serial.print(F(" V -> ")); Serial.print(vb * K, 2);
    Serial.print(F(" V  VMOT node=")); Serial.print(vm, 3); Serial.print(F(" V -> ")); Serial.print(vm * K, 2);
    Serial.println(F(" V"));
  }
}
