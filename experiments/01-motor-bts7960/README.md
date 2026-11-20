# 01: small gear motor on one BTS7960 (IBT-2)

Proves: the IBT-2 module, 20 kHz PWM with ramps and a reversing gap, the IS current sense through
the cape's divider network, and the 10 R ground-loop limiter R8. This is BRINGUP 4.2b done with an
Arduino instead of the AI-64.

## Parts

IBT-2 module (M1), the small DC gear motor, 12 V bench supply with a 1 A limit, the bench Nano
(CH340, old bootloader), R8 10 R, R10A + R11A 820 R, R10B + R11B 220 R, C10 + C11 2.2 uF,
4 x 1N4148 (two in series per channel, cathode bands towards GND).

## Board and upload

Nano clone, ATmega328P, mini-USB, CH340 on `/dev/ttyUSB0`, old ATmegaBOOT (2 KB at 0x7800,
57600 baud):

```sh
arduino-cli compile -b arduino:avr:nano:cpu=atmega328old .
arduino-cli upload  -b arduino:avr:nano:cpu=atmega328old -p /dev/ttyUSB0 .
picocom -b 115200 --echo --omap crlf /dev/ttyUSB0      # Ctrl-A Ctrl-X quits
```

An Uno works with the same pins (`-b arduino:avr:uno`, `/dev/ttyACM0`).

## Nano pinout (top view, USB on the left)

```
 USB  D12 D11 [D10] [D9]  D8 [D7]  D6  D5  D4 (D3)  D2  GND RST RX0 TX1
      D13 3V3 REF [A0] [A1] A2  A3  A4  A5  A6  A7 [5V] RST [GND] VIN
```

`[ ]` used in this test, `( )` reserved (D3 = DRV_ARM, used in 02). The other GND (top row, next to
D2) is the same ground.

## Wiring

| Nano pin | Row | To | Note |
|---|---|---|---|
| D9 | top, 4th from USB | IBT-2 pin 1 RPWM | 20 kHz, Timer1 |
| D10 | top, 3rd from USB | IBT-2 pin 2 LPWM | 20 kHz, Timer1 |
| D7 | top, 6th from USB | IBT-2 pins 3 R_EN + 4 L_EN | both on one wire, like EN_LEFT on J2 |
| A0 | bottom, 4th from USB | node R of the R_IS network | |
| A1 | bottom, 5th from USB | node L of the L_IS network | |
| 5V | bottom, 4th from the right | IBT-2 pin 7 VCC | module logic, from USB |
| GND | bottom, 2nd from the right | IBT-2 pin 8 GND through R8 10 R | ground-loop limiter, as on the cape |
| GND | | supply - | one common negative |
| D3 | top, 10th from USB | free | DRV_ARM: 500 Hz while enabled (used in 02) |

Current-sense network, once per channel (R: R10A/R10B/C10/D10, L: R11A/R11B/C11/D11):

```
IBT-2 R_IS ---[820R]---+--- node R ---> Nano A0
                       |
          +------------+------------+
        [220R]       [2.2uF]   1N4148 x2 (bands to GND)
          |            |            |
         GND          GND          GND
```

Power side:

| From | To | Note |
|---|---|---|
| Supply + (12 V, 1 A limit) | IBT-2 B+ | supply OFF while wiring |
| Supply - | IBT-2 B- and Nano GND | |
| Motor | IBT-2 M+ / M- | |

A first run without the IS networks is fine: the motor tests work, the current readings are
meaningless until A0 / A1 are wired.

## Procedure

1. M1 / M2 first (module unpowered): R_IS and L_IS to GND, RPWM / LPWM / R_EN / L_EN to GND. Note
   the values below; set `rmod 1000` if the IS resistor is 1 k.
2. Supply off, upload, open the monitor (picocom above): `01-motor-bts7960 ready, outputs off`.
3. Supply on (12 V, 1 A). Nothing moves. `d 10`: the motor turns slowly, stops by itself after 5 s.
4. `d 25`, then `d -25` before it stops: the motor ramps to 0, pauses 100 ms, ramps the other way.
5. `d 25` then `x`: it stops at once (coasts, EN low). `d 25` then `s`: it ramps down and brakes.
6. `sweep`: copy the table below. Only the side whose high-side switch is on reports current
   (forward: R_IS, reverse: L_IS).
7. Stall test, only with the 1 A limit: hold the shaft at `d 15` for one second. Note the IS value.

## No motion: find it with a multimeter (no oscilloscope needed)

`hz 1` makes the PWM one pulse per second (back with `hz 20000`); an LED with 1 k from a pin to GND
blinks, a multimeter on DC volts swings. Then `d 50` and measure, black probe on the Nano GND:

| # | Point | Expect | If not |
|---|---|---|---|
| 1 | serial monitor | `duty=50.0 ... en=1` lines | the command did not arrive: line ending, wrong port |
| 2 | Nano D7 | 5 V steady | sketch / pin |
| 3 | Nano D9 | 0 / 5 V once per second (at 20 kHz: 2.5 V DC average) | sketch / pin |
| 4 | IBT-2 pins 3 AND 4 (R_EN, L_EN) | 5 V on both | one EN open: its half bridge stays off, no current path |
| 5 | IBT-2 pin 1 (RPWM) | as D9 | jumper / breadboard row |
| 6 | IBT-2 pin 7 (VCC) to pin 8 (GND) | 5 V (a little less: R8) | module logic unpowered |
| 7 | IBT-2 B+ to B- | the supply voltage, and it must STAY above 6 V when the motor is driven | below about 5.5 V the BTS7960 switches off: weak supply (a 9 V block battery sags), current limit too low |
| 8 | IBT-2 M+ to M- | 0 / supply once per second | 1-7 good and nothing here: that half bridge is dead: try `d -50` (the other side), then the second module |
| 9 | motor alone on the supply | turns | motor / its wiring |

Each BTS7960 chip is one half bridge: forward needs chip A's high side and chip B's low side, so the
motor only gets power when BOTH EN pins are high and both chips work.

## Pass

* No motion at power-up, after reset, or with the Nano unplugged (module pull-downs: M2).
* Reverse always passes through 0 with a pause; `x` stops at once.
* IS grows with the load and is 0 on the side that is not driven; the stall value matches the
  supply's current reading within about 30 % (kILIS has a wide spread: it is a trip signal, not a
  meter).

## Measured

| Item | Value |
|---|---|
| M1: R_IS / L_IS to GND | |
| M2: RPWM / LPWM / R_EN / L_EN to GND | |
| Free-running current at 25 % (supply / IS) | |
| Stall current at 15 % (supply / IS) | |
