# 04: e-stop sense and the voltage dividers

Proves: the PC817 e-stop sense (U2, R6 10 k, D5 1N4148, R7 10 k pull-up, C4 100 nF) and the
battery / motor-bus dividers (R20 / R22 180 k, R21 / R23 10 k, C20 / C21 100 nF). On the AI-64 the
divider nodes go to 1.8 V ADC pins: 29.2 V (full charge) gives 1.54 V, so the ratio leaves margin.

## Parts

U2 PC817, R6 (1/2 W), R7, D5, C4, R20-R23, C20, C21, Uno, bench supply 12-29 V, a push button or
a wire to play the e-stop.

## Wiring

| From | To | Note |
|---|---|---|
| Supply + through the "e-stop" button (closed = normal) | VBRK node | |
| VBRK | R6 10 k -> OPTO_A = U2 pin 1 (dot) | |
| OPTO_A | D5 cathode (band); D5 anode to GND | reverse protection of the LED |
| U2 pin 2 | GND | |
| U2 pin 3 (emitter) | GND | |
| U2 pin 4 (collector) = ESTOP_SENSE | Uno D2; R7 10 k to Uno 5V; C4 to GND | cape: R7 to 3V3 |
| Supply + (direct) | R20 180 k -> VBAT node -> R21 10 k -> GND; C20 node to GND; node -> A0 | |
| VBRK (after the button) | R22 180 k -> VMOT node -> R23 10 k -> GND; C21; node -> A1 | stands in for VMOT |
| Supply - | GND and Uno GND | |

## Procedure

1. Measure the Uno 5V pin and set `VREF` in the sketch if it is not 5.00 V.
2. 12 V, button closed: `sense=low`, VBAT and VMOT about 12 V. Open the button: `E-STOP`, VMOT
   drops towards 0 (C21 discharges through R23 in about 5 ms).
3. Repeat at 24 V and 29 V. Compare VBAT with a meter: within 2 %.
4. Lower the supply until the sense goes high with the button closed: the opto's lowest working
   voltage (expected below 8 V: LED 1.2 V, 10 k, CTR >= 50 %).
5. Bounce: press the button hard 10 times; note the `edges=` counts (C4 filters, the firmware
   debounces: the R5F reads the level, not the edges).

## Pass

Sense follows the button at 12, 24 and 29 V; dividers within 2 % of the meter; lowest working
voltage below 10 V.

## Measured

| Item | Value |
|---|---|
| VBAT reading vs meter at 12 / 24 / 29 V | |
| Lowest VBRK that still reads "released" | |
| Edges per press (bounce) | |
