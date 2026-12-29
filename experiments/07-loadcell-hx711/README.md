# 07: load cells on two HX711 (joystick, stick side)

Proves: both 2 kg cells through two HX711 boards with a shared SCK at 80 SPS, before the ESP-IDF
joystick firmware (chariot-firmware `joystick/`) takes over with its 8-direction calibration. Answers
BUILD-ORDER M12 (HX711 count, RATE pin) and M13 (cell output).

## Wiring (sheets `out/wiring/11a-joystick-cells`, `11c-joystick-controller`)

| From | ESP32-C3 | Uno |
|---|---|---|
| HX711 A VCC, HX711 B VCC | 3V3 | 5V |
| both GND | GND | GND |
| both SCK (shared) | GPIO4 | D4 |
| HX711 A DT | GPIO5 | D5 |
| HX711 B DT | GPIO10 | D6 |
| RATE pin (pin 15 of the chip, often a pad or jumper) | VCC = 80 SPS | |

Cells: red E+, black E-, green S+ (A+), white S- (A-). The 10 M burn-out resistors (RB1-RB4: S+ to
E+, S- to E-) go on the HX711 terminals; leave them off for step 1, add them in step 4.

## Procedure

1. `r`: rate 80 SPS (10 SPS means RATE is low: fix it). Both raw values stable, sd below about 100
   counts unloaded.
2. `t` (unloaded), then hang a known weight (e.g. 500 g) on cell A's free end and type `ka 500`;
   same for B with `kb 500`. `s` streams grams.
3. Press the bar by hand both ways: the sign changes, the value returns to 0 within a few grams.
4. Add the burn-out resistors, `r` again: offset shifts slightly, noise unchanged. Pull one green
   wire: that channel goes to full scale (about +-8 388 607): the firmware treats that as a fault.

## Pass

80 SPS on both, return to zero within 0.5 % of the test weight, open-wire saturates.

## Measured

| Item | Value |
|---|---|
| M12: HX711 count on hand, RATE pin state | |
| Rate (SPS) | |
| Counts per gram, cell A / B | |
| Noise (g, sd) unloaded | |
| M13: rated output (mV/V) on the label | 1.0 (owner, 2026-12-29) |
