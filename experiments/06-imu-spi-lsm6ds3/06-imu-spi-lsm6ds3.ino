// 06-imu-spi-lsm6ds3: the purple I160/60S3 breakouts (LSM6DS3, WHO_AM_I 0x69; LSM6DS3TR-C 0x6A)
// on SPI, two chip selects on one bus like SPI6 on the cape (cape IMU / left + right camera IMU),
// 833 Hz accel + gyro, data-ready on INT1, gap statistics, and a bit-error test of the 0.7 m
// Cat5e harness at several clock rates.  Board: ESP32-C3 (3.3 V logic: no level shifting).
//   arduino-cli -b esp32:esp32:esp32c3:CDCOnBoot=cdc
//
// Pins: GPIO4 = SCLK (breakout SCL), GPIO6 = MOSI (SDA), GPIO5 = MISO (SAO),
//       GPIO7 = CS dev 0, GPIO10 = CS dev 1, GPIO3 <- INT1 dev 0, GPIO1 <- INT1 dev 1.
//       Breakout 3V3 pin to the ESP32 3V3, VIN unconnected.
#include <Arduino.h>
#include <SPI.h>

const int SCK_ = 4, MISO_ = 5, MOSI_ = 6;
const int CS[2] = {7, 10}, INT_[2] = {3, 1};
uint32_t clk = 4000000;
bool present[2];
volatile uint32_t cnt[2], lastUs[2], maxGap[2], gaps[2];

void IRAM_ATTR isr(int d) {
  uint32_t now = micros();
  if (cnt[d]) { uint32_t g = now - lastUs[d]; if (g > maxGap[d]) maxGap[d] = g; if (g > 1800) gaps[d] = gaps[d] + 1; }
  lastUs[d] = now; cnt[d] = cnt[d] + 1;
}
void IRAM_ATTR isr0() { isr(0); }
void IRAM_ATTR isr1() { isr(1); }

void xfer(int d, uint8_t reg, uint8_t *buf, size_t n, bool read) {
  SPI.beginTransaction(SPISettings(clk, MSBFIRST, SPI_MODE3));
  digitalWrite(CS[d], LOW);
  SPI.transfer(read ? (reg | 0x80) : reg);
  for (size_t i = 0; i < n; i++) buf[i] = SPI.transfer(read ? 0 : buf[i]);
  digitalWrite(CS[d], HIGH);
  SPI.endTransaction();
}
uint8_t rd(int d, uint8_t r) { uint8_t v; xfer(d, r, &v, 1, true); return v; }
void wr(int d, uint8_t r, uint8_t v) { xfer(d, r, &v, 1, false); }

bool initDev(int d) {
  uint8_t who = rd(d, 0x0F);
  Serial.printf("dev %d (CS GPIO%d): WHO_AM_I = 0x%02X %s\n", d, CS[d], who,
                who == 0x69 ? "LSM6DS3" : who == 0x6A ? "LSM6DS3TR-C" : "-- not found");
  if (who != 0x69 && who != 0x6A) return false;
  wr(d, 0x12, 0x01); delay(20);         // CTRL3_C: software reset
  wr(d, 0x12, 0x44);                    // BDU + register auto-increment
  wr(d, 0x10, 0x7C);                    // CTRL1_XL: 833 Hz, +-8 g
  wr(d, 0x11, 0x7C);                    // CTRL2_G: 833 Hz, 2000 dps
  wr(d, 0x0D, 0x02);                    // INT1_CTRL: gyro data ready
  return true;
}

void readSample(int d, int16_t v[6]) {  // gyro x y z, accel x y z
  uint8_t b[12]; xfer(d, 0x22, b, 12, true);
  for (int i = 0; i < 6; i++) v[i] = (int16_t)(b[2 * i] | (b[2 * i + 1] << 8));
}

void stats() {
  float sum[2][6] = {{0}}; uint32_t n[2] = {0, 0};
  for (int d = 0; d < 2; d++) {
    cnt[d] = 0; maxGap[d] = 0; gaps[d] = 0;
    if (present[d]) { int16_t v[6]; readSample(d, v); }   // clears a latched data-ready level
  }
  uint32_t seen[2] = {0, 0}, t0 = millis();
  while (millis() - t0 < 1000) {
    for (int d = 0; d < 2; d++) {
      if (!present[d] || cnt[d] == seen[d]) continue;
      seen[d] = cnt[d];
      int16_t v[6]; readSample(d, v);
      for (int i = 0; i < 6; i++) sum[d][i] += v[i];
      n[d]++;
    }
  }
  for (int d = 0; d < 2; d++) {
    if (!present[d]) continue;
    Serial.printf("dev %d: drdy %lu/s read %lu/s  max gap %.2f ms  gaps>1.8ms %lu\n", d,
                  (unsigned long)cnt[d], (unsigned long)n[d], maxGap[d] / 1000.0, (unsigned long)gaps[d]);
    if (!n[d]) continue;
    Serial.printf("       gyro dps %.2f %.2f %.2f   accel g %.3f %.3f %.3f\n",
                  sum[d][0] / n[d] * 0.070, sum[d][1] / n[d] * 0.070, sum[d][2] / n[d] * 0.070,
                  sum[d][3] / n[d] * 0.000244, sum[d][4] / n[d] * 0.000244, sum[d][5] / n[d] * 0.000244);
  }
}

void bitErrors() {                      // WHO_AM_I 20000 x per clock rate
  const uint32_t rates[] = {1000000, 2000000, 4000000, 8000000, 10000000};
  uint32_t keep = clk;
  for (int d = 0; d < 2; d++) {
    if (!present[d]) continue;
    uint8_t ref = rd(d, 0x0F);
    for (uint32_t r : rates) {
      clk = r; uint32_t bad = 0;
      for (int i = 0; i < 20000; i++) if (rd(d, 0x0F) != ref) bad++;
      Serial.printf("dev %d at %2lu MHz: %lu errors / 20000\n", d, (unsigned long)(r / 1000000), (unsigned long)bad);
    }
  }
  clk = keep;
}

void setup() {
  Serial.begin(115200); delay(1500);
  for (int d = 0; d < 2; d++) { pinMode(CS[d], OUTPUT); digitalWrite(CS[d], HIGH); pinMode(INT_[d], INPUT); }
  SPI.begin(SCK_, MISO_, MOSI_, -1);
  for (int d = 0; d < 2; d++) present[d] = initDev(d);
  if (present[0]) attachInterrupt(INT_[0], isr0, RISING);
  if (present[1]) attachInterrupt(INT_[1], isr1, RISING);
  Serial.println("'r' 1 s statistics, 'e' harness bit-error test, 'f <MHz>' SPI clock, 'i' re-init");
}

void loop() {
  if (!Serial.available()) return;
  char c = Serial.read();
  if (c == 'r') stats();
  else if (c == 'e') bitErrors();
  else if (c == 'f') { long m = Serial.parseInt(); if (m > 0 && m <= 10) clk = m * 1000000UL; Serial.printf("SPI clock %lu MHz\n", (unsigned long)(clk / 1000000)); }
  else if (c == 'i') { for (int d = 0; d < 2; d++) present[d] = initDev(d); }
}
