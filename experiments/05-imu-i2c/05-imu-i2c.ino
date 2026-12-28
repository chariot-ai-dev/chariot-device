// 05-imu-i2c: GY-521 (MPU-6050) at 1 kHz on I2C, plus whatever else answers on the bus
// (the compass board: LIS3MDL 0x1C/0x1E, LSM6DSOX 0x6A/0x6B).  Same register setup as the
// ArduPilot MPU6000 backend uses for this chip.  Board: Arduino Uno / Nano.
//
// Pins: A4 = SDA, A5 = SCL (400 kHz), D2 <- MPU INT (data ready).  GY-521 VCC to 5V (it has
// its own 3.3 V regulator and pull-ups), AD0 to GND (address 0x68).
#include <Arduino.h>
#include <Wire.h>

const uint8_t MPU = 0x68, PIN_INT = 2;
volatile uint32_t drdy = 0;
void onInt() { drdy++; }

uint8_t rd(uint8_t a, uint8_t r) {
  Wire.beginTransmission(a); Wire.write(r);
  if (Wire.endTransmission(false)) return 0xFF;
  Wire.requestFrom(a, (uint8_t)1);
  return Wire.available() ? Wire.read() : 0xFF;
}
void wr(uint8_t a, uint8_t r, uint8_t v) { Wire.beginTransmission(a); Wire.write(r); Wire.write(v); Wire.endTransmission(); }

void scan() {
  Serial.println(F("I2C scan:"));
  for (uint8_t a = 0x08; a < 0x78; a++) {
    Wire.beginTransmission(a);
    if (Wire.endTransmission()) continue;
    Serial.print(F("  0x")); Serial.print(a, HEX);
    if (a == 0x68 || a == 0x69) { Serial.print(F(" WHO_AM_I(0x75)=0x")); Serial.print(rd(a, 0x75), HEX); Serial.print(F(" (MPU-6050: 0x68)")); }
    if (a == 0x1C || a == 0x1E) { Serial.print(F(" WHO_AM_I(0x0F)=0x")); Serial.print(rd(a, 0x0F), HEX); Serial.print(F(" (LIS3MDL: 0x3D)")); }
    if (a == 0x6A || a == 0x6B) { Serial.print(F(" WHO_AM_I(0x0F)=0x")); Serial.print(rd(a, 0x0F), HEX); Serial.print(F(" (LSM6DSOX: 0x6C, LSM6DS3: 0x69)")); }
    Serial.println();
  }
}

bool initMpu() {
  wr(MPU, 0x6B, 0x80); delay(100);          // reset
  wr(MPU, 0x6B, 0x01); delay(10);           // clock = gyro X PLL
  wr(MPU, 0x1A, 0x03);                      // DLPF 44 Hz -> 1 kHz internal rate
  wr(MPU, 0x19, 0x00);                      // sample rate = 1 kHz
  wr(MPU, 0x1B, 0x18);                      // gyro +-2000 dps
  wr(MPU, 0x1C, 0x10);                      // accel +-8 g
  wr(MPU, 0x37, 0x10);                      // INT: push-pull, active high, cleared by any read
  wr(MPU, 0x38, 0x01);                      // data-ready interrupt
  return rd(MPU, 0x75) == 0x68;
}

bool sample(int16_t v[7]) {
  Wire.beginTransmission(MPU); Wire.write(0x3B);
  if (Wire.endTransmission(false)) return false;
  if (Wire.requestFrom(MPU, (uint8_t)14) != 14) return false;
  for (uint8_t i = 0; i < 7; i++) { int16_t h = Wire.read(); v[i] = (h << 8) | Wire.read(); }
  return true;
}

void stats() {           // 1 s: data-ready rate, read rate, means, noise
  int16_t v[7]; float sum[7] = {0}, sq[3] = {0}; uint32_t n = 0, err = 0;
  noInterrupts(); drdy = 0; interrupts();
  uint32_t t0 = millis(), seen = 0;
  while (millis() - t0 < 1000) {
    if (drdy == seen) continue;
    seen = drdy;
    if (!sample(v)) { err++; continue; }
    for (uint8_t i = 0; i < 7; i++) sum[i] += v[i];
    for (uint8_t i = 4; i < 7; i++) sq[i - 4] += (float)v[i] * v[i];
    n++;
  }
  if (!n) { Serial.println(F("no samples: check INT on D2 and the wiring")); return; }
  Serial.print(F("drdy=")); Serial.print(drdy); Serial.print(F("/s read=")); Serial.print(n);
  Serial.print(F("/s err=")); Serial.println(err);
  Serial.print(F("accel g: "));
  for (uint8_t i = 0; i < 3; i++) { Serial.print(sum[i] / n / 4096.0f, 3); Serial.print(' '); }
  Serial.print(F(" |a|=")); float ax = sum[0] / n / 4096.0f, ay = sum[1] / n / 4096.0f, az = sum[2] / n / 4096.0f;
  Serial.println(sqrt(ax * ax + ay * ay + az * az), 3);
  Serial.print(F("gyro dps mean / rms: "));
  for (uint8_t i = 0; i < 3; i++) {
    float m = sum[4 + i] / n, rms = sqrt(sq[i] / n - m * m);
    Serial.print(m / 16.4f, 2); Serial.print('/'); Serial.print(rms / 16.4f, 2); Serial.print(' ');
  }
  Serial.print(F(" temp C=")); Serial.println(sum[3] / n / 340.0f + 36.53f, 1);
}

void setup() {
  Serial.begin(115200);
  Wire.begin(); Wire.setClock(400000);
  pinMode(PIN_INT, INPUT);
  attachInterrupt(digitalPinToInterrupt(PIN_INT), onInt, RISING);
  scan();
  Serial.println(initMpu() ? F("MPU-6050 ready: 1 kHz, +-8 g, +-2000 dps") : F("MPU-6050 NOT found at 0x68"));
  Serial.println(F("'r' 1 s statistics (keep still), 's' scan again, 'i' re-init"));
}

void loop() {
  if (!Serial.available()) return;
  char c = Serial.read();
  if (c == 'r') stats(); else if (c == 's') scan(); else if (c == 'i') initMpu();
}
