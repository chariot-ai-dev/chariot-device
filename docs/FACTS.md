# Wheelchair prototype: hardware facts and decisions (pascal, 2026-11-19)
Controller: BeagleBone AI-64 (TDA4VM). Linux (Debian 13.5) on A72; ArduPilot Rover on Zephyr on MAIN R5F cluster 1 (lockstep);
TIDL perception (METEOR) on the C7x; PRU/RTU cores free. Logic level 3.3 V (ADC inputs 1.8 V max!). Fan on header J1 (USB-powered now; a PWM fan is ordered).
Zephyr-owned peripherals (pins from the Zephyr ai64 branch / ArduPilot board file):
- GPS (u-blox, UART, no compass): main_uart6: P9_14 = RX, P9_16 = TX.
- ExpressLRS receiver in MAVLink mode (460800 baud): main_uart4: P9_37 = RX, P9_38 = TX.
- Telemetry (optional): main_uart8: P8_28 = RX, P8_29 = TX.
- 2 x IMU on SPI (parts not chosen yet): McSPI6: P9_22 = CLK, P9_17 = CS0, P9_23 = CS1, P9_21 = D0/MOSI, P9_18 = D1/MISO.
- Motors: 2 x BTS7960 43 A H-bridge modules (one per side), pins RPWM, LPWM, R_EN, L_EN, R_IS, L_IS, VCC 5 V, GND; PWM <= 25 kHz.
  Needs: 74HCT245-class level shifter 3.3 V -> 5 V on PWM/EN, pull-downs so a floating/booting AI-64 = motors off,
  IS current sense through dividers to the ADC (1.8 V max). PWM pins NOT assigned yet (ePWM or PRU; ehrpwm4 = P9_25 known from kevinacahalan's overlay;
  PRU0 GPO17 = P8_11). 4 PWM + 2 EN GPIO + 2 brake GPIO + e-stop sense GPIO + up to 4 ADC to assign.
- Motors: 2 x ZD101AZ / MY1016Z-type 24 V 250 W brushed gear motors, 13-15 A rated, ~22 A at max torque, each with a 24 V electromagnetic
  parking brake (holds when unpowered): release via logic-level MOSFET + flyback diode; brake supply behind the e-stop breaker.
- Battery: LiFePO4 8S (25.6 V nominal, 29.2 V on charge; charged off-board, manual separation). BTS7960 module rating 27 V: prototype at reduced power;
  TVS + bulk capacitor on the motor supply; fuse.
- E-stop: electrical breaker on an external button cutting motor (and brake) power; optional GPIO sense to Zephyr.
- CAN-FD: later. Cameras: CSI on Linux.
Conflicts known: many header pins carry two SoC balls (a/b): the unused one must be disabled; UART4 pins are also PRU0 GPO14/15; never use PRG0_PRU0 GPO6 (board 3v3 enable);
eQEP not used (no encoders). Reference overlay with a full AI-64 header pin map: github.com/kevinacahalan/BeagleBoneAI64_Heterogeneous_App_Example custom_overlays/.
Software branches: perotheia/zephyr ai64, perotheia/ardupilot ai64 (hwdef/beaglebone_ai64). Allocation doc (pascal): (private artifact link removed at migration)

## Parts on hand (the user's photos, 2026-11-19)
- DC-DC QIF-0840-12-36W (8-40 V in, 12 V 3 A); DC-DC Daygreen B10-1224-05 (10-30 V in, 5 V 10 A, non-isolated).
- 2 x BTS7960 IBT-2 modules (74HC244 buffer on board).
- IMUs: GY-521 MPU-6050 (several), GY-LSM6DS3 (several), Grove IMU 9DOF v2.2, Adafruit LSM6DSOX + LIS3MDL.
- 4 x IP camera module SSC377D + IMX335, 12 V, RJ45; Ethernet switch HORACO LG720S-4T1GT; 60 mm fan (variant unknown).
- Transistor kit TO-92, 20 each: A1015, BC327-25, BC337-25, C1815, S8050, S8550, 2N2222A, 2N2907A, 2N3904, 2N3906.
- P-MOSFET TO-220 x 10, bag 'IRF9540N' (family label 9540 / 9630 / 9610 / 9530: read the marking): used as brake switches Q1 / Q2.
- TIP42C PNP TO-220 x 10 (not used). Electrolytic 1000 uF 16 V x 8 (5 V / 12 V rails only): C5.
- One small DC gear motor: first bench load. Breadboards: one 830-point, at least one small.
- 4 x Gravitech RJ45-TERM breakout (RJ45 jack to 8 screw terminals + small proto area): 3 with the screw terminal fitted, 1 jack only. Evaluated in docs/DESIGN.md section 9.
- Camera 1 (model MCL12D2_AF, 12 V) is on the bench LAN (its address is bench state, not tracked).
- The purple 'I160 / 60S3' IMU breakouts are LSM6DS3 (seller listing): used on SPI6 for the cape IMU (J9) and both front camera IMUs.
- Manual control parts (user, 2026-11-19): 2 kg load cell(s) (count to be confirmed), HX711 load-cell ADC board(s), ESP32-C3, one push button: for a fixed (isometric, force-sensing) joystick.
- USB-C splitter GYH3916B (bus-powered, 1 x C male up, 3 x C female): bench tests only; the chair uses a powered USB 2.0 hub (to buy, fed from PS1 via F8).
