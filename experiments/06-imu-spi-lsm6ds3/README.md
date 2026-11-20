# 06: LSM6DS3 on SPI (cape IMU and the two camera IMUs)

Proves: the purple I160/60S3 breakouts in SPI mode at 833 Hz, two chip selects on one bus (as
SPI6 on the cape: CS P9_23 left camera, CS P8_21 right camera, CS0 P9_17 cape IMU), and the 0.7 m
Cat5e harness with the 47 R series resistors (R40-R45 at the cape end, R46-R49 at the carrier end;
sheet `out/wiring/10-camera-imu`).

## Board

ESP32-C3 (3.3 V logic). An Uno would need level shifting on SCLK / MOSI / CS: do not.

## Wiring, step 1: one breakout, short jumpers

| Breakout pin (right row) | ESP32-C3 |
|---|---|
| VIN | not connected |
| 3V3 | 3V3 |
| GND | GND |
| SCL (= SPC, clock) | GPIO4 |
| SDA (= SDI, MOSI) | GPIO6 |
| CS | GPIO7 |
| SAO (= SDO, MISO) | GPIO5 |
| INT1 (left row) | GPIO3 |

## Step 2: second breakout

Same SCL / SDA / SAO / 3V3 / GND, its own CS on GPIO10 and INT1 on GPIO1.

## Step 3: the harness

Build one camera IMU harness as sheet 10 (JST-XH 8 both ends, 0.7 m Cat5e, pairs 1-2 SCLK/GND,
3-6 MISO/GND, 4-5 MOSI/3V3, 7-8 CS/INT1), with 47 R in SCLK, MOSI, CS at the ESP32 end and 47 R in
MISO and INT1 at the breakout end, 100 nF + 10 uF across 3V3 / GND at the breakout. Put dev 1 at
the far end.

## Procedure

1. Upload, open the monitor: `dev 0: WHO_AM_I = 0x69 LSM6DS3` (or 0x6A).
2. `r` with the board still: drdy and read about 833/s, max gap below 1.8 ms, gaps 0.
3. Tilt: the accel vector follows; spin: the gyro follows.
4. Step 3, `e`: zero errors up to at least 4 MHz through the harness (Zephyr runs SPI6 at
   1-4 MHz). Note where errors start.

## Pass

833/s on both devices with no gaps; 0 errors at 4 MHz over the harness.

## Measured

| Item | Value |
|---|---|
| WHO_AM_I (each breakout) | |
| Rate / max gap, dev 0 and dev 1 | |
| Highest clock with 0 errors, short / harness | |
