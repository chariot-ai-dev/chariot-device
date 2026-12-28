# wc-hardware: wheelchair prototype interconnect (BeagleBone AI-64)

Electrical interconnect of the wheelchair prototype: BeagleBone AI-64 (Zephyr / ArduPilot on the
R5F), two BTS7960 drivers, two 24 V motors with parking brakes, 8S LiFePO4 battery, e-stop,
IMUs, GPS, ExpressLRS, four IP cameras. Subject s-8d45f1a0.

**Read this first: `docs/BUILD-ORDER.md` (one page: what to measure, what to build when), then
`docs/BRINGUP.md` (tests in order) and `docs/DESIGN.md` (why).**

## What to build from

| You want | Open |
|---|---|
| Which AI-64 pin does what | `docs/pin-allocation.md` |
| Off-board wiring (battery, fuses, e-stop, drivers, motors, brakes, sensors, cameras) | `out/wiring/1-battery`, `2-supply`, `3a-estop-loop`, `3b-contactor`, `4-motor-power`, `5a-link-cape-end`, `5b-link-driver-end`, `6-brakes`, `7-sensors`, `8-radio`, `9-vision-network`, `10-camera-imu`, `11a`-`11d` joystick, `12-usb` (`.pdf` / `.png` / `.svg`, A4 landscape) |
| The logic board (breadboard for logic tests, soldered proto cape for the prototype) | `out/kicad/wc-prototype.pdf` (schematic), `docs/board-links.md` (every link, tick list), `out/cape/cape-placement.png` + `docs/cape-placement.md` (where each part sits) |
| Parts to buy | `bom/bom.md` / `bom/bom.csv` |
| Net by net | `docs/netlist.md` |
| Tools and how to regenerate | `docs/TOOLING.md` |

## Two build levels

1. **Breadboard, logic only.** AI-64 pins to U1 / U3 / the connectors with jumper wires, a scope
   or LEDs on the outputs, GPS / ELRS / IMUs attached. No 24 V on a breadboard, ever
   (bring-up stages 1 and 2).
2. **Soldered proto cape.** Same circuit on a BeagleBone proto cape: no loose jumpers on the
   headers. Only signals, the logic rails and the two brake currents (about 0.5 A each) pass
   through it. Battery, main fuse, contactor, drivers and motors are wired off-board in
   6 mm2 / 4 mm2 with one ground star point.

## The safety idea in four lines

* A booting, reset, crashed or unpowered AI-64 leaves every motor input low and both brakes
  applied: pull-downs on both sides of the level shifter, and a dead-man monostable that
  enables the shifter only while the firmware toggles DRV_ARM.
* The e-stop button cuts the contactor coil and the brake supply itself; the controller stays on.
* Nothing at 5 V or 24 V can reach a 3.3 V pin; the analog pins never see more than 1.4 V.
* The firmware sees the e-stop loop (ESTOP_SENSE), the battery (VBAT_SENSE), the motor bus
  (VMOT_SENSE) and four motor currents.

## Open points (need a person or the board)

1. BTS7960 over-voltage lock-out at 27.6 V against an 8S pack (29.2 V full) and no place for
   regenerated energy: prototype rules in DESIGN.md section 2; real fix = other drivers or a brake chopper.
2. Verify on the parts: IBT-2 IS resistor (1 k or 10 k) and input pull-downs, GY-521 pull-up value,
   QIF converter isolation, Ethernet switch input range, fan variant, brake coil current,
   the 20 k of the AI-64 analog pins, the proto cape's hole grid.
3. SPI6 IMUs (cape J9, front camera harnesses J11 / J12): wired; firmware with opus.
4. Linux overlay (pascal): release main_gpio2, main_i2c2, tscadc0, ehrpwm0/4/5, uart6, uart8;
   no pad pull-ups on the pins of the table.
5. E-stop contactor and button are not bought yet: BOM gives the required ratings.

## Regenerate

```sh
make all     # docs + wiring + kicad (ERC, netlist check, exports) + cape
```

Sources: `hw/pins.py` (pin allocation) and `hw/design.py` (parts and every wire). Everything
under `docs/pin-allocation.md`, `docs/board-links.md`, `docs/netlist.md`, `docs/cape-placement.md`,
`bom/`, `wiring/`, `kicad/` and `out/` is generated: edit the sources, not the outputs.
