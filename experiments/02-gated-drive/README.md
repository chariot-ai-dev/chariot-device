# 02: level shifter + dead-man (the motor-off guarantee)

Proves the most important safety property of the cape: the 8 driver outputs (4 PWM, 2 EN,
2 brake) are low unless the controller keeps toggling DRV_ARM, and stay low while it boots, hangs
or leaves a pin floating. The Uno plays the AI-64 and checks it automatically.

## Parts

U1 SN74AHCT541N, U3 CD74HCT123E, RN1 + RN2 (8 x 10 k bussed SIP-9, pin 1 = dot = common), R1 10 k,
R2 100 k, R3 10 k, C3 + C7 100 nF, C6 220 nF film, Uno. C5 (1000 uF) is not needed on the
breadboard.

## Wiring (U1 and U3 as on the cape sheet `out/kicad/wc-prototype-5-motor-drive.svg`)

| From | To |
|---|---|
| Uno 5V / GND | breadboard rails |
| U1 pin 20 VCC, pin 10 GND | rails, C3 across pins 20 / 10 |
| U1 pins 1 and 19 (OE1#, OE2#) | together = OE_N; R3 10 k to 5 V; U3 pin 4 (1Q#); Uno D2 |
| U1 pins 2..9 (A1..A8) | Uno D4..D11; RN1 pins 2..9; RN1 pin 1 to GND |
| U1 pins 18..13 (Y1..Y6) | Uno A0..A5; RN2 pins 2..7 |
| U1 pin 12 (Y7), pin 11 (Y8) | Uno D12, D13; RN2 pins 8, 9; RN2 pin 1 to GND |
| U3 pin 16 VCC, pin 8 GND | rails, C7 across pins 16 / 8 |
| U3 pin 1 (1A#) | GND |
| U3 pin 2 (1B) = DRV_ARM | Uno D3; R1 10 k to GND |
| U3 pin 3 (1CLR#) | 5 V |
| U3 pin 14 (1Cext) | C6 220 nF to pin 15 |
| U3 pin 15 (1RCext) | R2 100 k to 5 V |
| U3 pins 9, 10, 11 | GND (unused half) |

Optional: an LED + 1 k on each output to watch it by eye (the Uno reads them anyway).

## Procedure

Upload, open the monitor, type `t`. Then pull the Uno's USB cable while watching the LEDs: none
may flash.

## Pass

All 7 steps PASS. Expected numbers: timeout about 10 ms (8.6-11.2 ms from the R and C tolerance;
the test accepts 6-14 ms), lowest holding toggle rate about 100-120 Hz.

## Measured

| Item | Value |
|---|---|
| Timeout, stopped low / high | |
| Lowest toggle rate that holds | |
| Self-test failures | |
