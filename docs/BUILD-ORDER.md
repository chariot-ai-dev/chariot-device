# Build order (one page)

The 27 V rule and every test step are in `BRINGUP.md`; this page only says what to build when.

## Measure first (10 minutes, multimeter, nothing powered) and report the values

| # | Measure | Why it matters | Value |
|---|---|---|---|
| M1 | Each BTS7960 module: R_IS to GND, L_IS to GND | 1 k or 10 k: sets the current scale | |
| M2 | Each BTS7960 module: RPWM, LPWM, R_EN, L_EN to GND | must be a pull-down, not open | |
| M3 | AI-64 off: P9_33, P9_35, P9_36, P9_37, P9_39, P9_40 to GND | about 20 k expected; anything else: stop | |
| M4 | The GY-521 (MPU-6050): SDA to VCC and SCL to VCC | 4.7 k or 2.2 k pull-ups (2.2 k is fine with one board) | |
| M5 | 12 V converter (QIF): IN- to OUT- | 0 ohm = common negative | |
| M6 | Ethernet switch: DC input range on the label | must include 20 to 30 V, else it goes on 12 V | |
| M7 | Fan: voltage and 3 or 4 wires | decides its supply and whether it can be PWM-controlled | |
| M8 | Each brake coil: resistance | gives the brake current (24 V / R), sizes F4 | |
| M9 | Proto cape: holes between the headers (columns x rows) | the placement sketch assumes 30 x 15 | |
| M10 | Pin-1 marks of P8 and P9 on the AI-64 against `out/cape/cape-placement.png` | orientation check before soldering | |
| M11 | Marking on the P-MOSFETs from the "IRF9540N" bag | IRF9540N / 9530 / 9630 are fine, IRF9610 is not | |
| M12 | HX711 boards: how many on hand, and is the RATE pin (pin 15) tied to GND or to a jumper | need 2, at 80 SPS | |
| M13 | Load cells: rated output (mV/V) on the label, and the deflection gap available for end stops | sets the scale and the stops | rated output 1.0 mV/V (label, 2026-12-29); gap open |
| M14 | AI-64 M.2 slot: free? which standoff position (2230 / 2242)? | decides the microphone card size | |

## Stage A: breadboard, logic only (no 24 V anywhere)

* Parts: U1 SN74AHCT541N, U3 CD74HCT123E, RN1, RN2, R1, R2, R3, C3, C5, C6, C7; jumper wires; GPS, ELRS receiver, one GY-521 (I2C), the compass board; one GY-LSM6DS3 on SPI6 once its driver exists.
* Sheets: schematic pages 2 (controller), 5 (motor-drive), 8 (sensors-radio) of `out/kicad/wc-prototype.pdf`; build list = the sections "Level shifter, dead-man and driver connectors", "IMU sockets and GPS connector", "ExpressLRS connector" of `board-links.md` (the J connectors are simply the loose jumper ends).
* Power: AI-64 on its usual supply; the breadboard takes 5 V from P9_7 / P9_8 and 3.3 V from P9_3 / P9_4.
* Before power: BRINGUP 0.7 to 0.9. Then BRINGUP stage 1 (steps 1.1 to 1.6) and stage 2.
* Done when: the 8 outputs stay low through a boot, follow the firmware only while DRV_ARM toggles, drop within 10 ms when the core is halted; I2C, GPS and ELRS answer.

## Stage B: soldered proto cape

* Parts: everything marked "buy" in `bom/bom.md` that sits on the logic board, plus the stage A parts moved over.
* Sheets: `out/cape/cape-placement.png`, `cape-placement.md` (hole of every pin), `board-links.md` (tick every row), schematic pages 5 to 8.
* Order: sockets and connectors, then resistors and diodes (band = K), then capacitors, MOSFETs last; ICs go into their sockets after the 0.7 short check.
* Before power: BRINGUP stage 0 completely. Then stage 1 on the bench supply (no AI-64), then stage 2.

## Stage C: power wiring, no drivers

* Parts: F1 + holder, S0, bus bars XP / XN / XM, F2, F3, F6, F7, both converters, e-stop button S1, contactor K1 + D1, X12, F4 + XB, D2.
* Sheets: `out/wiring/1-battery`, `2-supply`, `3a-estop-loop`, `3b-contactor`, `9-vision-network`, `6-brakes`.
* Bench supply (24 V, 3 A limit) instead of the battery: BRINGUP stage 3.

## Stage D: drivers, then motors

* Sheets: `out/wiring/4-motor-power`, `5a-link-cape-end`, `5b-link-driver-end` (RJ45-TERM driver links: NOT ETHERNET, label them).
* BRINGUP stage 4 (drivers, no motors; then the small gear motor as the first load, step 4.2b), stage 5 (motors on stands, 5 A limit), stage 6 (battery, on the ground, current limit raised in steps).

## Still to buy or decide

E-stop button with a DC-13 3 A contact, contactor (EV200 class), battery disconnect switch,
fuses and holders, proto cape, the small parts of the BOM. Open design items: `docs/wc-hardware-README.md`.
