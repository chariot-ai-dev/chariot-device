# Bring-up checklist

Work top to bottom; do not skip a stage. Tools: multimeter, bench supply with current limit
(0 to 30 V, 3 A or more), oscilloscope or logic analyser, clamp meter for stage 6.
Record every measured value in the right-hand column of a printed copy.

## Read first: the 27 V rule

The BTS7960 drivers work up to 27.5 V and lock out between 27.6 and 30 V. A full 8S LiFePO4
pack is 29.2 V. So, for every stage with motors:

* charge to 28.0 V at most and let the pack rest: **do not drive above 27.0 V pack voltage**;
* the firmware enables the bridges only below 27.0 V (VBAT_SENSE and VMOT_SENSE) and ramps down
  when the bus passes 27.4 V;
* decelerate gently: braking pushes energy back into the bus and nothing but the battery absorbs it;
* S0 (battery disconnect) off for charging and for any wiring work.

## 0. Before any power: checks with the multimeter

| # | Check | Expect |
|---|---|---|
| 0.1 | Each IBT-2 unpowered: resistance R_IS to GND and L_IS to GND | 1 k or 10 k: write it down (sets the current scale, DESIGN.md section 4) |
| 0.2 | Each IBT-2: RPWM, LPWM, R_EN, L_EN to GND | a pull-down (1 k to 30 k), not open |
| 0.3 | AI-64 unpowered: P9_39, P9_40, P9_33, P9_36, P9_35 to GND | about 20 k each (the on-board 10 k + 10 k). If not 20 k: stop and tell pascal |
| 0.4 | The GY-521: SDA to VCC and SCL to VCC; the GY-LSM6DS3: pin order on the silk screen against J9 | 4.7 k or 2.2 k (both fine with one board); pin order VCC GND SCL SDA CS SDO INT1 INT2 |
| 0.5 | QIF 12 V converter: IN- to OUT- | 0 ohm = non-isolated |
| 0.6 | Ethernet switch label: DC input range | must include 20 to 30 V, else feed it from X12 |
| 0.7 | Logic board, nothing plugged in: +5V rail to GND, +3V3 rail to GND, VBRK (J4.1) to PGND (J4.2) | no short (> 1 k) |
| 0.8 | Logic board: every link of docs/board-links.md ticked; polarity of C5, D3, D4, D5, D10 to D13 (band = K), Q1 / Q2 marking (IRF9540N / 9530 / 9630, not 9610) and pinout G-D-S, Q4 / Q5 pinout E-B-C, U1 / U3 / U2 pin 1 | correct |
| 0.8b | J2.8 and J3.8 to the GND rail | 10 ohm each (R8, R9) |
| 0.8c | Continuity J2 pin k to IBT-2 header pin k through RJ1, cable, RJ2 (and J3 / RJ3 / RJ4), k = 1..8 | 1 to 1 each, no short between neighbours |
| 0.9 | Logic board: U1 pins 11 to 18 to GND | 10 k each (RN2); U1 pins 2 to 9 to GND: 10 k each (RN1) |
| 0.10 | Power wiring: F1 within 20 cm of BAT+, all lugs crimped and tight, B- of both drivers to XN | pull test on every lug |
| 0.11 | TVS D2 band to VMOT, bulk capacitors + to B+ | correct |

## 1. Logic board alone on the bench supply (no AI-64, no drivers)

| # | Do | Expect |
|---|---|---|
| 1.1 | 5.0 V, limit 100 mA, into the +5V rail | current < 20 mA |
| 1.2 | Measure U1 pin 1 / 19 (OE#) | about 5 V: outputs disabled |
| 1.3 | All 8 outputs (J2.1 to 4, J3.1 to 4, R4.1, R5.1) | 0 V |
| 1.3b | 24 V (limit 50 mA) on J4.1 against J4.2, a 1 k resistor from J4.3 to J4.2, then J4.4 to J4.2 | 0 V across the 1 k (brake switch off); gate of Q1 / Q2 = 24 V |
| 1.4 | Feed a 1 kHz 0 / 3.3 V square wave into DRV_ARM (P8_14 position) | OE# goes low and stays low |
| 1.5 | Stop the square wave (leave it high, then low) | OE# back to 5 V after about 10 ms, both times |
| 1.6 | With the square wave on, put 3.3 V on each U1 input in turn | the matching output goes to 5 V, the others stay 0 V; with the set-up of 1.3b the BRAKE inputs put 24 V on J4.3 / J4.4 (gate at 12 V) |
| 1.7 | 24 V, limit 50 mA, between J4.1 (+) and J4.2: measure ESTOP_SENSE with 3.3 V on the +3V3 rail | low with 24 V, high without |
| 1.8 | 5 V through 1 k into J2.5, J2.6, J3.5, J3.6 in turn; then 24 V through 3.3 k (7 mA) | header node about 0.54 V; then 1.2 to 1.4 V (clamp). Never above 1.5 V |
| 1.9 | 29 V on J4.5, then on J4.6 | VBAT_SENSE, then VMOT_SENSE node: 1.5 V without the AI-64 |

## 2. AI-64 with the logic board, no 24 V

| # | Do | Expect |
|---|---|---|
| 2.1 | Plug the cape (or the breadboard jumpers) with the AI-64 off; power the AI-64 from PS1 on the bench supply (24 V, limit 2 A) | boots as before; 5.0 to 5.2 V at the barrel plug |
| 2.2 | While it boots, watch the 8 outputs and OE# | outputs stay 0 V, OE# stays high through reset, U-Boot, Linux boot and Zephyr start |
| 2.3 | Boot again with everything connected | boot mode unchanged (no strap is touched) |
| 2.4 | Zephyr self-test (opus): each GPIO and PWM pin toggled one at a time, DRV_ARM toggling | the right output, and only it, moves; 20 kHz PWM, 0 to 5 V at J2 / J3 |
| 2.5 | Halt the R5F core (remoteproc stop) while PWM is at 50 % | all outputs 0 V within about 10 ms |
| 2.6 | I2C scan | 0x68, 0x1C, 0x6A; SDA / SCL idle 3.0 to 3.3 V |
| 2.6b | IMU 2 in J9 and both camera IMU harnesses (J11, J12) plugged: P9_22 to GND with the AI-64 off, then boot | not pulled low (> 4 k to GND); boots normally (BOOTMODE1) |
| 2.6c | Zephyr self-test (opus): WHO_AM_I of the three SPI6 IMUs (CS0, CS1, CS3), INT1 edges on P8_16, P9_11, P9_13 | 0x69 (or 0x6A, TR-C variant) at reg 0x0F from each LSM6DS3; INT1 toggles at the set ODR; stamped samples arrive on Linux over RPMsg |
| 2.6d | Joystick on J14, ESP32-C3 USB on the hub (data-only cable): measure 5 V at JS1.1, no voltage between the USB cable's VBUS and the stick | 5 V from the cape only |
| 2.6e | Joystick self-test: frames at 100 Hz on the R5F (opus), grip released -> neutral; unplug the joystick cable -> neutral within 100 ms; disconnect one cell signal wire -> FAULT | as stated |
| 2.7 | GPS and ELRS connected | NMEA / UBX on uart6, MAVLink at 460800 on uart8 |
| 2.8 | ADC: read all five channels with the inputs open, then 1.0 V on each header pin | 0, then about 0.5 V at the ball (the board halves it) |

## 3. Power network, no drivers connected (B+ wires off the modules)

| # | Do | Expect |
|---|---|---|
| 3.0 | S0 off | everything dead, also the AI-64 |
| 3.1 | Bench supply 24 V, limit 3 A, in place of the battery, S0 on | converters start: 5 V and 12 V present; cameras and switch up |
| 3.2 | E-stop released | K1 closes, VMOT = 24 V, VBRK = 24 V, ESTOP_SENSE low, VMOT_SENSE = VBAT_SENSE |
| 3.3 | Press the e-stop | K1 opens, VBRK = 0 V at once, ESTOP_SENSE high, VMOT_SENSE decays to 0, AI-64 keeps running |
| 3.4 | BRAKE_L, then BRAKE_R high (DRV_ARM toggling) | the brake clicks free; brake current per coil: write it down (expect 0.3 to 0.7 A) |
| 3.5 | Brake released, press the e-stop | brake engages at once, even while VMOT is still decaying |
| 3.6 | Brake released, stop DRV_ARM | brake engages within about 0.1 s |
| 3.7 | Supply raised to 29.2 V | nothing but D2 leakage (< 1 mA extra); VBAT_SENSE reads 29.2 V |

## 4. Drivers connected, motors disconnected

| # | Do | Expect |
|---|---|---|
| 4.1 | B+ / B- of both modules connected, driver links plugged (Dupont leads at the IBT-2: pin 1 = RPWM, check against the silk screen; patch cables NOT into the switch), supply limit 2 A | quiescent current < 100 mA |
| 4.2 | EN high, PWM 20 % forward, then reverse, each side | M+ / M- average about 20 % of VMOT with the right sign |
| 4.2b | FIRST LOAD: the small gear motor on M+ / M- of one driver, bench supply 12 V limited to 1 A, duty 0 to 50 % both ways, then the other driver | turns both ways, speed follows the duty; the IS reading rises with load (hold the shaft lightly); stop DRV_ARM: motor stops |
| 4.3 | Unplug a driver-link patch cable with the bridge enabled | that bridge switches off |

## 5. Motors on stands (wheels off the ground), supply limited

| # | Do | Expect |
|---|---|---|
| 5.1 | Bench supply 24 V limited to 5 A; release brakes; 10 % duty forward and reverse, each motor | smooth rotation, right direction; note which sign is forward |
| 5.2 | Clamp meter on one motor lead against the ADC reading at 3 or 4 loads | amps per ADC volt: store the calibration per channel |
| 5.3 | E-stop while turning at 30 % | brakes engage at once, motors stop, no reset of the AI-64, VMOT spike < 40 V on the scope |
| 5.3b | Release the e-stop without a new arm command | nothing moves, brakes stay applied |
| 5.4 | Stop DRV_ARM while turning | same, within 10 ms + brake delay |

## 6. Battery, motors loaded, current limit

| # | Do | Expect |
|---|---|---|
| 6.1 | Battery voltage below 27.0 V (charged to 28.0 V at most, rested) | else the BTS7960 over-voltage lock-out may stop the bridges |
| 6.2 | Firmware current limit 10 A per motor; chair on blocks, then on the ground at walking pace | no fuse, heatsinks < 60 C after 5 minutes |
| 6.3 | Gentle deceleration from full prototype speed; watch VMOT_SENSE | bus stays below 27.5 V |
| 6.4 | Raise the limit in steps to 15 A continuous / 22 A peak | F1 40 A holds; wiring stays cool |
