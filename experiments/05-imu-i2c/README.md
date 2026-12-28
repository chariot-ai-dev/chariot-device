# 05: cape IMU (GY-521 MPU-6050) and the compass on I2C

Proves: the GY-521 in socket J8 (address 0x68, AD0 low, data-ready interrupt) and the compass
board on J10 sharing one I2C bus, as ArduPilot will see them on the AI-64's I2C2 (P9_19 SCL,
P9_20 SDA). Answers BUILD-ORDER M4 (pull-up value).

## Wiring

| GY-521 | Uno | Compass board (Adafruit LSM6DSOX + LIS3MDL) | Uno |
|---|---|---|---|
| VCC | 5V | VIN | 5V |
| GND | GND | GND | GND |
| SCL | A5 | SCL | A5 |
| SDA | A4 | SDA | A4 |
| AD0 | GND | | |
| INT | D2 | | |

Before connecting (M4): unpowered GY-521, SDA to VCC and SCL to VCC: 4.7 k or 2.2 k. With the
compass board on the bus too, the pull-ups are in parallel: below 1.5 k total, remove one set.

## Procedure

1. Upload, open the monitor: the scan lists 0x68 (WHO_AM_I 0x68), 0x1C (0x3D), 0x6A (0x6C).
2. Board flat and still, `r` a few times.
3. Turn it on each of its six faces, `r` each time: one axis about +-1 g, |a| stays 1.00 +- 0.03.

## Pass

drdy = read = 1000/s with err = 0; |a| within 3 % of 1 g on all faces; gyro rms below 0.1 dps
still; all three addresses answer.

## Measured

| Item | Value |
|---|---|
| M4: GY-521 pull-ups | |
| Rate / errors | |
| Accel offsets (6 faces) | |
| Gyro mean / rms still | |
