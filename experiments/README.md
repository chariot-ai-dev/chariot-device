# Breadboard experiments (Arduino first, then the AI-64 header)

Each experiment builds ONE block of the cape on a breadboard and drives it from an Arduino, so the
block is proven before it is soldered and before the AI-64 touches it. Part references (U1, R10A,
Q4 ...) are the cape's own, from `hw/design.py`, so a breadboard that passes can be moved over
one to one. When a block passes here, the same breadboard is driven from the AI-64 header in the
bench session (`/bigdata/work/pascal/board/BENCH-*.md`, blocks C-F; BUILD-ORDER stage A).

| # | Experiment | Board | Cape block / parts it proves | Supply |
|---|---|---|---|---|
| 01 | `01-motor-bts7960`: small gear motor on one IBT-2, ramps, reverse gap, current sense | Uno / Nano | J2, IS divider R10A/B C10 D10, R8 | 12 V bench, 1 A limit |
| 02 | `02-gated-drive`: level shifter + dead-man, automatic self-test | Uno / Nano | U1, U3, RN1, RN2, R1, R2, R3, C3, C6, C7 | USB 5 V only |
| 03 | `03-brake-driver`: high-side P-MOSFET brake switch | Uno / Nano | Q1, Q4, R4, R24, R26, D3 | 12 V bench (24 V later) |
| 04 | `04-estop-vbat`: e-stop opto sense + battery / motor voltage dividers | Uno / Nano | U2, R6, R7, D5, C4, R20-R23, C20, C21 | 12-24 V bench |
| 05 | `05-imu-i2c`: GY-521 MPU-6050 (+ compass board) on I2C | Uno / Nano | J8, J10 (cape IMU, ArduPilot) | USB |
| 06 | `06-imu-spi-lsm6ds3`: LSM6DS3 on SPI at 833 Hz, two chip selects, 0.7 m harness | ESP32-C3 (3.3 V) | J9, J11/J12, R40-R45 (camera IMUs) | USB |
| 07 | `07-loadcell-hx711`: two HX711 on a shared SCK, raw counts, tare, scale | ESP32-C3 (or Uno) | joystick stick side (sheet 11a/11c) | USB |
| 08 | `08-gps-uart`: u-blox NMEA, fix, 5 Hz switch | ESP32-C3 (or Uno) | J6, R30, R31 | USB |

Not on the Arduino: the ExpressLRS receiver (MAVLink at 460800 baud, test it on the AI-64, bench
block B) and the camera rig.

## Rules (same as the bench sheet)

* Motor supply OFF while wiring. Bench supply current limit 1 A for 01 and 03, raise only for a
  measured reason. The Uno's GND is joined to the supply's negative (one common negative, like
  the chair).
* 3.3 V parts (LSM6DS3, ESP32-C3, u-blox RX) never see 5 V logic: 06-08 use the ESP32-C3, or the
  dividers given in that README.
* Never touch the AI-64 header from these breadboards until the block passed here.
* Each sketch prints at 115200 and answers `help`.

## Build and upload

```sh
arduino-cli compile -b arduino:avr:uno experiments/01-motor-bts7960
arduino-cli upload  -b arduino:avr:uno -p /dev/ttyACM0 experiments/01-motor-bts7960
arduino-cli monitor -p /dev/ttyACM0 -c baudrate=115200
# Nano clone with the old bootloader (the bench board, CH340 on /dev/ttyUSB0): -b arduino:avr:nano:cpu=atmega328old
# ESP32-C3 SuperMini: -b esp32:esp32:esp32c3:CDCOnBoot=cdc
make experiments        # compiles all eight (no upload)
```

No libraries are needed: the sensors are read with their registers directly, so the numbers can
be compared with the Zephyr / ArduPilot drivers later.

## Result log

Write the results in each experiment's README table (the "Measured" column) and commit them: they
answer BUILD-ORDER M1, M2, M4, M8, M12, M13.
