# 08: u-blox GPS on a UART

Proves: the GPS module, its baud rate and its fix, before it goes on cape connector J6 (UART6:
P9_14 RX, P9_16 TX, with R30 2.2 k into the AI-64 and R31 470 R out).

## Wiring

| GPS | ESP32-C3 | Uno |
|---|---|---|
| VCC | 5V | 5V |
| GND | GND | GND |
| TX | GPIO20 (through 2.2 k, as R30) | D8 |
| RX | GPIO21 (through 470 R, as R31) | D9 through 1 k, with 2 k from the GPS RX to GND |

## Procedure

1. Upload, open the monitor. `NMEA 5-8/s bad=0` at 9600 means the baud matches (most modules ship
   at 9600; if nothing arrives try `b 38400`, `b 115200`).
2. At a window or outdoors: `fix=1` (GPS) or `2` (DGPS/SBAS) within a few minutes, sats >= 6,
   hdop below 2.
3. `5`: the sentence rate rises 5x (the module accepted UBX). `1` restores it. Not saved: a power
   cycle returns to the module's stored setting (ArduPilot configures it at every boot).

## Pass

bad = 0, fix with >= 6 satellites, UBX command accepted.

## Measured

| Item | Value |
|---|---|
| Module type / factory baud | |
| Time to first fix (cold, window) | |
| Satellites / HDOP | |
