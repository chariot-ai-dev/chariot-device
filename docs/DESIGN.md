# Electrical design notes

Sources of every number: TDA4VM datasheet SPRSP36L, AI-64 Rev B1 schematic (sheets 19, 25, 29),
BTS7960 datasheet Rev 1.1, CD74HCT123 / SN74AHCT541 datasheets, Daygreen B10-1224-05 sheet.
Items marked **VERIFY** could not be confirmed from a document and are bring-up checks.

## 1. Two build levels

| Level | What | Carries |
|---|---|---|
| 1 breadboard | logic tests only: UART, I2C, GPIO, PWM, dead-man, level shifter with an LED or scope on the outputs | signals and the 5 V / 3.3 V logic rails; **never** VMOT, brake current or motor current |
| 2 proto cape | the real prototype: everything of `docs/board-links.md` soldered on a BeagleBone proto cape (`out/cape/cape-placement.png`) | signals, logic rails, 2 x brake current (about 0.5 A each) through J4 |

High current (battery, main fuse, contactor, BTS7960 B+/B-, motors) is wired off-board with lugs
and terminal blocks: diagrams 1 to 4 in `out/wiring/`.

## 2. Power network

```
BT1 8S LiFePO4 --F1 40 A-- S0 --+-- XP (VBAT_F) --+-- F2 5 A --+-- PS1 5 V 10 A --> AI-64 barrel jack   ALWAYS ON
                          |                 |            +-- PS2 12 V 3 A --> X12: 4 cameras, fan
                          |                 |            +-- F6 1 A ------> Ethernet switch
                          |                 |            +-- J4.5 --------> battery voltage sense
                          |                 +-- F3 5 A -- S1 e-stop (NC) --+-- K1 coil
                          |                 |                              +-- F4 3 A --> XB (VBRK): brakes, e-stop sense
                          |                 +-- K1 contact --> XM (VMOT) --+-- M1 B+, M2 B+ (+ C1, C2)
                          |                                                +-- D2 TVS
                          |                                                +-- F7 1 A --> J4.6: VMOT sense
BT1- ---------------------+-- XN: the single ground star point
```

* S0 is the battery disconnect switch (after the main fuse, 60 A DC or more): it is the only
  way to switch the always-on branch off. Off for charging, transport and any wiring work.
* The e-stop button S1 itself interrupts two things: the K1 coil (K1 opens, the motors lose the
  battery) and the brake supply VBRK (brakes engage by spring). The brake supply is deliberately
  NOT taken from VMOT: after K1 opens, the bulk capacitors and a rolling motor keep VMOT up and
  would hold the brakes released. The controller, cameras and network stay powered.
* S1 switches inductive DC (contactor coil + two brake coils, 1 to 2 A): its contact block must
  be rated DC-13, 3 A or more at 24 V (a plain "10 A 250 VAC" contact is not enough).
  F3 5 A carries the coil pull-in (EV200: about 3.8 A for 0.13 s, then 0.13 A) plus the brakes;
  F4 3 A carries only the brakes (measure the coil current in bring-up 3.4).
* A welded K1 cannot keep the brakes released. It is detected by VMOT_SENSE (P9_37): e-stop
  open (ESTOP_SENSE high) but VMOT still at battery voltage.
* The firmware must require a new arm command after the e-stop is released.
* Wire sizes: 6 mm2 (AWG 10) battery to F1 to XP to K1 to XM and BT1- to XN (both motors, 30 A fuse);
  4 mm2 (AWG 12) per motor branch and motor lead (15 A continuous, 22 A peak); 0.75 mm2 (AWG 18)
  for every fused auxiliary branch (max. 5 A).
* F1 40 A (6 mm2 is good for it): two motors at 15 A continuous plus the always-on branch must not
  sit at the fuse rating, because a blown F1 also takes the controller down. Within 20 cm of BAT+.
* F2, F3, F7 sit in holders directly at the bus bar (lead under 10 cm): the thin wire behind
  them is otherwise only protected by F1.
* Both converters are non-isolated (Daygreen sheet: "NON-ISOLATED"; QIF: **VERIFY** continuity
  IN- to OUT-): their outputs share the battery negative. Daygreen input range 10 to 30 V:
  29.2 V (full charge) is inside, with 0.8 V margin: do not connect a charger while it is on the chair.
* 12 V budget: 4 cameras x 0.2 to 0.4 A (**VERIFY**) + fan 0.2 A = 1.0 to 1.8 A of 3 A.
* Ethernet switch: 5 ports = 4 cameras + AI-64, no spare port for a laptop. Its supply range is
  not documented (**VERIFY** on the label). Drawn on the 24 V always-on branch through F6;
  if the label does not cover 20 to 30 V, move it to X12 (12 V).
* 5 V: PS1 feeds only the AI-64 barrel jack. The logic board takes 5 V from the AI-64 pins
  P9_7 / P9_8 (SYS_5V, 250 mA per pin) and 3.3 V from P9_3 / P9_4 (250 mA per pin), so the logic
  rails exist exactly when the AI-64 is powered (also on USB-C on the bench).

| Rail | Loads | Estimate | Limit |
|---|---|---|---|
| SYS_5V | U1, U3, 2 x IBT-2 logic (74HC244), GPS 50 mA, ELRS 150 mA | about 250 mA | 500 mA |
| 3V3 | 2 x GY-521 8 mA, compass board 5 mA, pull-ups | about 20 mA | 500 mA |

### Known limits of the BTS7960 on an 8S pack (open issue)

BTS7960 operating range is 5.5 to 27.5 V; its over-voltage lock-out switches the bridge off
between 27.6 and 30 V (absolute maximum 45 V, so no damage). An 8S LiFePO4 pack is above 27.6 V
fresh off the charger (29.2 V) and whenever regenerative braking lifts the bus. Consequences:
the drivers may refuse to drive until the pack has settled below about 27.4 V, and a hard
deceleration can trip the lock-out (both half-bridges then freewheel through the high side).
**Prototype rule (firmware, told to opus):** enable the bridges only while VMOT_SENSE and
VBAT_SENSE read below 27.0 V; if the bus rises above 27.4 V while driving, stop accelerating
and ramp down gently (do not switch the bridges off under regeneration). Charge to 28.0 V at
most (3.50 V per cell) and let the pack rest below 27.0 V before driving. Long term: drivers
rated for 36 V or more.

### Motor bus protection

* D2 5KP30A on the bus bars with short leads: absorbs the spike when K1 opens under load or the
  battery lead comes off while a motor regenerates. Stand-off 30 V (above the 29.2 V of a full
  pack, where it leaks microamps, not milliwatts), breakdown 33.3 to 36.8 V. Its rated clamp is
  48.4 V at 103 A, i.e. about 0.11 ohm above breakdown: at the 44 A both motors can deliver it
  clamps at 42 V or less, under the 45 V absolute maximum of the BTS7960. (A 5KP28A would clamp
  lower but its breakdown, 31.1 V minimum and less when cold, is too close to 29.2 V.)
* C1 / C2 2200 uF 63 V low-ESR directly in each driver's B+ / B- terminals: PWM ripple current.
* Inrush: closing K1 charges 4400 uF from the battery in one step (some hundred amps for under a
  millisecond). Use a contactor with a high make rating (TE EV200 class); a small 50 A contactor
  can weld. A pre-charge resistor is deliberately not fitted because it would bridge the e-stop
  contact. Never close K1 with the motors commanded.
* Regeneration (open issue): a braking motor pushes current back into the bus. Into a full
  battery the BMS may disconnect; with K1 open the bus floats. Then only D2 limits the voltage,
  and a TVS absorbs pulses, not continuous power. Prototype rules: charge to 28.0 V at most,
  limit deceleration in firmware, watch VMOT_SENSE and stop driving above 27.4 V. Proper fix
  for the real chair: a brake chopper (MOSFET + about 2 ohm 100 W resistor switched at 30.5 V).
* D1 1N4007 across the K1 coil; D3 / D4 UF4007 from each switched brake + to ground (cathode
  to the switched +). The plain diode makes a brake engage about 50 to 100 ms late.

### Brake switches: built from parts on hand

Each brake is switched on the HIGH side by a P-MOSFET IRF9540N (Q1 / Q2: -100 V, 0.12 ohm, so
about 40 mW at 0.6 A) driven by a 2N3904 (Q4 / Q5):

```
VBRK --+----------- S  Q1 IRF9540N  D ---- J4.3 ---- brake + ... brake - ---- XN (bus bar)
       |            G                  |
     [10 k R24]-----+                [D3 UF4007, cathode up]
                    |                  |
                 [10 k R26]           GND
                    |
U1 Y7 --[10 k R4]-- B  Q4 2N3904  C
                       E -- GND
```

* U1 output high: Q4 conducts, the gate sits at half of VBRK (R24 = R26), so VGS is -12 V at
  24 V and -14.6 V at 29.2 V (limit +-20 V): fully on. U1 hi-Z or low: R24 holds the gate at
  the source: off, brake applied. No logic-level N-MOSFET has to be bought.
* The brake current no longer passes through the logic board's ground: brake - goes straight
  to the bus bar XN.
* Read the marking on the TO-220 parts: the bag label lists a family. IRF9540N, IRF9530 and
  IRF9630 are all fine here; an IRF9610 (3 ohm) would get hot: do not use it.
* The TIP42C (PNP) would also work as the high-side switch but needs about 25 mA of base
  current through a 1 k 1 W resistor: not used.
* Other parts on hand: the 1000 uF 16 V capacitors serve as C5 on the 5 V rail (16 V parts:
  never on the 24 V bus); the small gear motor is the first load in bring-up stage 4.

## 3. Logic levels to the BTS7960 modules

The IBT-2 module buffers RPWM, LPWM, R_EN, L_EN with a 74HC244 supplied from header pin 7.

| Option | Verdict |
|---|---|
| A: module VCC = 5 V, SN74AHCT541 level shifter on the logic board | **chosen**. AHCT inputs take 3.3 V as high (VIH 2.0 V), are safe with VCC off, and the 5 V outputs meet the HC244's 3.5 V. One output-enable pin switches all 8 channels: this is the dead-man. |
| B: module VCC = 3.3 V, direct drive | works on paper (BTS7960 VIH max 2.15 V on INH, 2.0 V on IN; HC244 at 3.3 V switches near 1.65 V) and saves the shifter, but there is then no common output enable, the brake MOSFETs still need 5 V gate drive, and every pin needs its own guaranteed pull-down. Not used. |

### Safe state: outputs off unless the firmware is alive

* U1 outputs are enabled only while OE# is low. OE# is pulled to 5 V by R3 and pulled low by
  U3 (CD74HCT123, retriggerable monostable) for 10 ms (8.6 to 11.2 ms) after each rising edge
  of DRV_ARM. The firmware toggles DRV_ARM from its 1 kHz thread; a halted, crashed, reset or
  unpowered core stops the edges and all 8 outputs go hi-Z within about 10 ms.
* With U1 hi-Z, RN2 (8 x 10 k) pulls RPWM, LPWM, R_EN, L_EN and both brake gates low: bridges
  disabled (BTS7960 INH low = sleep), brakes applied. The module's own input pull-downs
  (**VERIFY**, bring-up 0.2) do the same if a driver-link wire breaks or the cable is unplugged.
* Driver links: J2 / J3 (1 x 8 header on the cape) -> RJ45-TERM -> straight Cat5e patch cable ->
  RJ45-TERM -> 8 Dupont leads onto the IBT-2 header (sheets 5a / 5b). The RJ45 latch is keyed,
  so the cable cannot be plugged in turned round; only the Dupont leads at the IBT-2 header need
  care (pin 1 = RPWM, compare with the module's silk screen). These jacks are NOT ETHERNET:
  label them; a patch into the switch or a camera would put 5 V and PWM on an Ethernet port.
* Linux must leave the pad pull-ups of these pins off: a 20 k pull-up against the 10 k of RN1
  would put a U1 input at 1.1 V.
* RN1 (8 x 10 k) holds the U1 inputs low while the AI-64 pins are hi-Z (reset, boot, before
  pinmux), so even an enabled U1 outputs low.
* R1 holds DRV_ARM low at boot; U3's 1CLR# is tied high and 1A# low, so the only trigger is a
  rising edge on 1B. A single spurious edge enables U1 for at most about 11 ms with all inputs low.
* Firmware order (agreed with opus): PWM low, EN low, BRAKE low, then start toggling DRV_ARM;
  on fault or e-stop stop toggling first.
* Not covered by hardware: firmware that keeps toggling DRV_ARM while commanding wrong outputs.

## 4. Current sense (BTS7960 IS) to the ADC pins

IS is a current source: I_IS = I_load / kILIS (kILIS typ 8500, 6000 to 11000 at 30 A, 5000 to
12000 at 15 A), limited to 4 / 4.5 / 7 mA in a fault. It reports only while the high-side switch
conducts, so at PWM it is a pulse train. IBT-2 boards carry either 1 k or 10 k from IS to GND
(**VERIFY** by measuring R_IS to GND on the unpowered module; with 10 k alone the pin would reach
the battery voltage). The logic board therefore adds its own burden:

```
IS (J2/J3 pin 5, 6) --[ 820 R ]--+--[ 220 R ]-- GND        burden 1.04 k in parallel with the module's R
                                 +--[ 2.2 uF ]-- GND        low-pass about 350 Hz
                                 +--[2 x 1N4148 in series]-- GND   clamp about 1.2 to 1.4 V
                                 +---- AI-64 P9_39 / 40 / 33 / 36  (board: 10 k series + 10 k to GND)
```

| Module resistor | V at IS per amp | V at header per amp | 15 A | 22 A | fault (7 mA) |
|---|---|---|---|---|---|
| 10 k | 0.111 V | 23.2 mV | 0.35 V | 0.51 V | 1.38 V (clamped) |
| 1 k | 0.060 V | 12.5 mV | 0.19 V | 0.28 V | 0.75 V |

The header never exceeds about 1.4 V, so the 1.8 V rule holds whether or not the AI-64's own
10 k / 10 k divider is fitted; with it the ADC ball sees half (11.6 or 6.3 mV per amp, about
38 or 70 mA per LSB at 12 bit). kILIS spreads by +-30 %: calibrate each channel against a
clamp meter. A reading stuck near the clamp level means the driver reports a fault.

VBAT_SENSE (P9_35) and VMOT_SENSE (P9_37): 180 k / 10 k from VLOGIC (battery after F2) and
from VMOT (through F7): 29.2 V gives 1.04 V at the header with the AI-64's 20 k load (1.54 V
without), 0.52 V at the ADC ball; scale 28.0 V per volt at the header. With the AI-64 off a
divider can push at most 0.16 mA into the pin.

## 5. E-stop sense

VBRK (present only while the e-stop button is closed and F3 / F4 are intact) drives the PC817 LED through R6 10 k: 2.3 to 2.8 mA.
The transistor pulls ESTOP_SENSE low against R7 10 k to 3.3 V (0.33 mA: saturated with CTR of
50 % or more). LOW = e-stop loop closed, HIGH = e-stop pressed, fuse blown or wire broken. C4 gives
1 ms filtering. The LED side is galvanically separate from the 3.3 V side.

## 6. Sensors and radio

* I2C (main_i2c2, P9_19 SCL / P9_20 SDA, 400 kHz, agreed with opus): IMU 1 = GY-521 MPU-6050
  at 0x68 (AD0 low, socket J8) and the compass board Adafruit LSM6DSOX + LIS3MDL (0x6A / 0x1C,
  connector J10). Only one IMU on this bus: two at 1 kHz would load it too much (opus).
  Both powered from 3.3 V so no pull-up can reach 5 V. Pull-ups: GY-521 4.7 k (some clones
  2.2 k: **VERIFY**), Adafruit 10 k: 3.2 k (or 1.8 k) in total, fine for 400 kHz.
* IMU 2 and the two camera IMUs = the user's purple "I160 / 60S3" breakout, an LSM6DS3 (seller
  listing; WHO_AM_I 0x69 at reg 0x0F, 0x6A for the LSM6DS3TR-C variant: both accepted).
  Right row VIN 3V3 GND SCL SDA CS SAO, left row OCS INT2 INT1 SCX SDX; no level shifters,
  10 k pull-ups. SPI wiring: SCL = clock, SDA = MOSI, SAO = MISO, CS low = SPI mode, INT1 =
  data ready; OCS / SCX / SDX / INT2 stay open. Powered on the 3V3 pin, not VIN (bypasses the
  breakout's regulator). Cape: J9 (1 x 7) takes the right row, J13 a 3 cm lead to INT1.
  The 10 k pull-up on each board's SCL pin pulls SCLK = P9_22 up: that agrees with BOOTMODE1.
  P9_22 is also the BOOTMODE1 strap, pulled up on the AI-64: a pull-up on the breakout's SCL
  pad agrees with it; never fit a pull-down there. Check 2.3 in BRINGUP (boot with it plugged).
* Mount both IMUs rigidly on the cape (sockets J8 / J9), the cape near the chair's centre.
  Compass on a 20 to 30 cm lead, away from motors, battery cables and the contactor.
* Front camera IMUs (one LSM6DS3 breakout per front camera, SPI mode), read by the R5F on SPI6 and
  forwarded to Linux over RPMsg with global-time-counter stamps (firmware: opus). CS: left
  P9_23 (SPI6_CS1), right P8_21 (SPI6_CS3 or GPIO CS); INT1: left P9_11, right P9_13.
  Harness (sheet 10): one 0.7 m Cat5e per camera, star from the cape connectors J11 / J12
  (JST-XH 8, NOT Ethernet), pairs 1-2 SCLK/GND, 3-6 MISO/GND, 4-5 MOSI/3V3, 7-8 CS/INT1.
  SCLK at most 4 MHz for these two devices. 47 R at the source end of every line: R40-R45 on
  the cape at the star split (SCLK, MOSI, CS), R46-R49 on the IMU carrier (MISO, INT1).
  3.3 V from the cape, 10 uF + 100 nF at each IMU. Each IMU sits on a small carrier board on
  plastic standoffs on the camera bracket, grounded only through its harness.
  The SPI6 clock P9_22 (BOOTMODE1, pulled up on the AI-64) now reaches three IMUs: none of the
  breakouts may pull it down (bring-up 2.6b checks it with all three plugged).
* GPS on main_uart6, ELRS on main_uart8. Series resistors: 2.2 k in the lines into the AI-64
  (R30, R32: at most 1.5 mA into the pin if the SoC is off while the module is powered), 470 R
  in the lines out of the AI-64 (R31, R33).
* P9_33, P9_35 to P9_40 are analog only. P9_37 / P9_38 are spare analog inputs, never UART.

## 7. Grounding

One star point: the bus bar XN at the battery negative. Each BTS7960 B- has its own 4 mm2 wire
to XN. The logic board is bonded to XN by the J4.2 wire (brake return and e-stop sense LED).
There are two more ground paths, and they are real:

* the IBT-2 logic ground (header pin 8 = B- on the module) in each driver-link cable. R8 / R9
  (10 R, fusible) sit in that wire on the logic board: the few mA of logic current drop 50 mV,
  but a loose B- lug can no longer push motor current through the driver link and the AI-64 (the
  resistor limits it and burns open).
* the AI-64 barrel jack through the non-isolated PS1 (the nets 0V_IN and 0V_12 in the netlist
  are the battery negative inside the converters). No load current is routed through it: the
  brakes return directly to XN, and J4.2 only carries the opto LED and flyback currents.
  An isolated 24 V to 5 V converter would remove this path (option for the real chair).

Current-sense consequence: the IS voltage is referred to the module's B-, the ADC to the logic
ground; at 22 A the B- lead drops some 60 mV, about 0.5 A of error. Calibrate under load.

## 8. Fan

The ordered 60 mm fan's variant (5 / 12 / 24 V, 3- or 4-pin) is not known. Drawn as a 12 V fan
on X12. A 4-pin PWM fan needs an open-drain 25 kHz drive (small N-MOSFET from a 3.3 V pin, the
fan pulls its PWM input up itself): not designed until the variant and a spare PWM pin are fixed.

## 9. The four RJ45-TERM breakouts (evaluation, not yet in the drawings)

**A. Passive PoE for the cameras (12 V on the spare pairs 4-5 / 7-8): possible, not recommended now.**

* Voltage drop is no issue: Cat5e is 24 AWG, 0.084 ohm/m per conductor; with two conductors per
  polarity the loop is 0.084 ohm per metre of cable. A camera draws about 0.2 to 0.4 A at 12 V,
  so 2 m of cable drops 0.07 V and even 5 m only 0.17 V (1.4 %). RJ45 contacts carry 1 A or more.
* The problem is the switch end. The HORACO ports are gigabit ports: they use all four pairs
  and their centre taps are terminated to chassis. 12 V must never reach a switch port, so each
  cable needs a splitter at BOTH ends: 8 breakouts for 4 cameras (4 on hand), or 4 bought
  passive-PoE injector / splitter pairs.
* The gain is one 2-wire lead less per camera on a chair where every camera is within about
  1 m of X12. Recommendation: keep the separate 12 V leads (sheet 9). Revisit only if the
  cameras end up far from the electronics box.

**B. Driver links (cape J2 / J3 to the BTS7960 header): BUILT this way (sheets 5a / 5b).**

RJ1 / RJ3 at the cape end, RJ2 / RJ4 at the driver end, a straight Cat5e patch cable between.
Marked NOT ETHERNET in the drawings and the BOM; use a cable of a different colour from the
Ethernet cables and label both plugs.

| Pair (T568B) | Pins | Signals |
|---|---|---|
| orange | 1-2 | RPWM, R_EN |
| green | 3-6 | LPWM, L_EN |
| blue | 4-5 | VCC 5 V, GND |
| brown | 7-8 | R_IS, L_IS |

**Crosstalk from the PWM pairs into the IS pair.** Cat5e near-end crosstalk between pairs is at
least 65 dB at 1 MHz and 35 dB at 100 MHz (TIA-568 limits), falling by about 15 dB per decade
towards low frequencies.

* 20 kHz fundamental: about 90 dB of isolation, so a 5 V PWM couples about 0.16 mV into an IS
  line; the RC filter on the cape (820 R into 220 R parallel to 2.2 uF: 173 ohm x 2.2 uF =
  0.38 ms, corner 420 Hz) attenuates 20 kHz by a further factor of about 48: **about 3 uV** at
  the ADC pin.
* Edges (few ns): worst case 35 dB gives spikes of about 90 mV for about 10 ns, i.e. 1 nV*s per
  edge, alternating in sign. Through the 0.38 ms filter one edge leaves **about 2.6 uV**.
* One ADC step is 0.88 mV at the header (1.8 V / 4096 at the ball, x 2 for the board's divider).
  Both effects are below 1 % of one step: negligible. The larger ripple is the IS signal itself
  (it is a pulse train at the PWM frequency), which the same filter reduces by about 34 dB.

## 10. Force joystick (manual control)

Built by the user: two 2 kg bar load cells (4-wire bridges, rated output 1.0 mV/V: label, read by the owner 2026-12-29) mounted 60 degrees apart on one
vertical bolt (the stick), read by two HX711 boards and an ESP32-C3 in the stick housing;
one mode button; a grip enable switch (added by this design). Sheets 11a-11d, 12; frame spec
`joystick/JOYSTICK-FRAME.md`; firmware: chariot-firmware [`joystick/`](https://github.com/chariot-ai-dev/chariot-firmware/tree/main/joystick).

* Cell geometry (60 deg, owner 2026-12-29, chosen to save space; earlier text said 30): along the bisector the
  force noise is 0.82 x one cell's, across it 1.41 x, and that direction uses 50 % of the cells' range.
  (90 deg would make both directions equal.) Each bar is one full bridge, so there is one signal per bar and
  no redundancy: a slowly failing cell cannot be told from a change of push.
* Calibration: hang known weights in at least 4 directions (e.g. 0, 90, 180, 270 deg, better 8), fit the 2 x 2 matrix by least squares, store it in the ESP32's NVS.
* HX711: one per cell, shared SCK, 80 SPS (RATE pin to VCC: lift pin 15 or set the jumper on
  the user's boards), run at 3.3 V so DOUT is 3.3 V logic. 10 M burn-out resistors S+ to E+ and
  S- to E- on each board's terminals: a broken signal wire drives the input to the rail.
* PROPOSAL, not built, for the owner's decision: make a lost cell supply visible too. The burn-out resistors catch an open
  signal wire only. With E+ or E- open the difference S+ - S- stays what it is without load (calculated from the resistors: +0.06 mV
  for a 350 ohm bridge, +0.17 mV for 1 k, as 0.3 and 1 N of these cells), so the HX711 shows a plausible, wrong force;
  what moves is the common mode, from 1.65 V to 0 V (E+ open) or 3.3 V (E- open). Per cell: a window comparator with CMOS
  inputs on S+ (about 1.1 V and 2.2 V) that closes a dual analog switch, S+ to E+ and S- to E- through 10 k each. That
  gives 57 mV (350 ohm) or 157 mV (1 k), far beyond the 12.9 mV of full scale: SATURATION fault, no change in the firmware. Not covered: a wrong gain, a
  slow drift, both supply wires open at once. Smaller fixed resistors do not help: they shift the healthy cell as much as the
  dead one. First measure on experiment 07 what each cell reads with the red wire pulled, the black one, both, and how long it takes to settle.
* Safety: every fault gives NEUTRAL and HOLD (saturation, abnormal noise, no conversion,
  stale or corrupt frames, ESP32 watchdog, unplugged cable). The grip enable switch takes 3.3 V
  from the cape and reaches the R5F directly on P8_26 (10 k pull-down on the cape: open cable
  = released) and the ESP32 through 10 k; drive needs BOTH "enabled". Auto-zero only while the
  grip is released.
* MECHANICAL END STOPS are mandatory: a 2 kg cell survives about 3 kg; a person can push 100 N.
  Gap about 1.2 x the cell's full-scale deflection (typically 0.2-0.5 mm) in all directions.
* Path: ESP32-C3 UART1 (GPIO7 TX, GPIO6 RX) -> main_uart1 of the R5F (P8_17 RX through 2.2 k,
  P8_18 TX through 470 R), 115200 8N1, 100 Hz frames. Linux is not in the path.
* Power: the stick runs ONLY from the cape 5 V over the joystick cable; its USB link carries
  no VBUS (data-only cable or a VBUS-blocking adapter).
* USB: one powered USB 2.0 hub on an AI-64 USB-A port, fed from PS1 through F8 3 A (not from
  the AI-64); the ESP32-C3 (service console + monitor copy of the frames) and the phone
  (tethering, voice, telemetry) plug in there. PS1 budget: AI-64 <= 4 A + hub/phone <= 2 A of
  10 A. USB 2.0 because USB 3 traffic disturbs the GPS.
* Priority: hardware e-stop > grip-enabled joystick > ELRS > autonomy, decided in the R5F;
  grip released = HOLD, no automatic resume; the phone only sends high-level requests.

## 11. DRAFT: microphone card for the M.2 slot (not built, for the user's decision)

Schematic only (`kicad/mic-card/`, `out/mic-card/mic-card.pdf`, source `hw/mic_design.py`,
`hw/gen_mic.py`): an M.2 2230 E-key card with a PCM1865 (4 differential inputs, slave, clocks
from BCK, TDM 4 slots on DOUT -> AXR3, I2C on the slot's I2C0 at 1.8 V, ALERT# as interrupt,
IOVDD 1.8 V from a TLV75518, AVDD 3.3 V through a ferrite), AC coupling, 1 k + 1 k + 8.2 nF
differential anti-alias (9.7 kHz) and an 8-line ESD array on a JST-GH 10 input connector; and
the small mic board per camera (ICS-40730 differential MEMS mic, MCP1703A 12 V -> 3.3 V LDO
from the camera's 12 V pair, OPA2322 as two unity buffers with 100 R build-out driving the
balanced pair). Open points: M.2 slot size / standoff and whether it is free, pcm186x TDM
support in the 6.12 kernel, I2C0 pull-ups already on the board (R1 / R2 DNP then), ICS-40730
land pattern, cable exit from the AI-64 enclosure, the switch-end split of the camera cables.
