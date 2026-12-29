"""Wheelchair prototype interconnect: parts + point-to-point wire list.

This file is the single source of the electrical design.  From it:
  hw/gen_wireviz.py  -> wiring/*.yml -> WireViz diagrams + BOM
  hw/gen_kicad.py    -> kicad/wc-prototype.kicad_sch (nets = connected wires)
  hw/gen_docs.py     -> docs/pin-allocation.md, docs/netlist.md, bom/bom.csv

A wire is W(diagram, net, "PART.pin", "PART.pin", colour, gauge).
Every wire is something the builder really places (a jumper, a cable core, or
two parts sharing a breadboard row: gauge "row").
"""
from dataclasses import dataclass, field
from pins import PINS, BY_SIGNAL

# ----------------------------------------------------------------------------
# wire classes
TRUNK = "6 mm2"     # AWG 10: battery, main fuse, contactor (both motors: 30 A fuse)
PWR = "4 mm2"       # AWG 12: one motor branch (15 A continuous, 22 A peak)
AUX = "0.75 mm2"    # AWG 18: fused auxiliary branches (<= 3 A)
LEAD = "0.25 mm2"   # AWG 24: signal leads to modules
ETHC = "ethernet"   # camera pigtail / Cat5e patch cable, 100BASE-TX
CATH = "cat5e harness"  # Cat5e cable, 0.7 m, JST-XH at both ends: camera IMU SPI, NOT Ethernet
USB = "usb"         # USB 2.0 cable
USBD = "usb-data"   # USB cable WITHOUT VBUS (data-only or VBUS-blocking adapter)
JOYC = "joystick cable"  # 6-core 0.25 mm2, 1-2 m, JST-XH 6 at both ends
PLUG = "plug-in"    # module plugged straight into its socket
RIB = "ribbon"      # (no longer used)
CAT = "cat5e"       # Cat5e patch cable between two RJ45-TERM boards: driver link, NOT Ethernet
BRD = "on-board"    # cape: soldered wire link; breadboard: jumper wire
JOIN = "joint"      # two part leads in the same solder joint / breadboard row


@dataclass
class Part:
    ref: str
    name: str                 # short type shown on diagrams
    pins: list                # [(pin id, label)]
    kind: str = "module"      # KiCad symbol family
    value: str = ""
    desc: str = ""            # BOM description
    mpn: str = ""             # example part number
    buy: bool = True          # appears in the BOM
    where: str = "breadboard" # breadboard | power | board | vehicle
    notes: str = ""

    def pin_label(self, pid):
        for p, l in self.pins:
            if str(p) == str(pid):
                return l
        raise KeyError(f"{self.ref} has no pin {pid}")


PARTS = {}


def part(ref, name, pins, **kw):
    assert ref not in PARTS, ref
    PARTS[ref] = Part(ref, name, [(str(a), b) for a, b in pins], **kw)
    return PARTS[ref]


def two(ref, name, value, a="1", b="2", **kw):
    return part(ref, name, [(a, a), (b, b)], value=value, **kw)


# ----------------------------------------------------------------------------
# controller
_ai_pins = [(p.header, p.signal) for p in PINS]
_ai_pins += [("P9_1", "GND"), ("P9_2", "GND"), ("P8_1", "GND"), ("P8_2", "GND"),
             ("P9_3", "3V3"), ("P9_4", "3V3"), ("P9_7", "SYS_5V"), ("P9_8", "SYS_5V"),
             ("P9_34", "GND (ADC return)")]
part("AI64", "BeagleBone AI-64, headers P8 / P9", _ai_pins, kind="ai64", buy=False,
     where="board", desc="BeagleBone AI-64 (have)")
part("JDC", "AI-64 barrel jack 5 V (5.5 / 2.1 mm, centre +)", [("+", "+5V"), ("-", "GND")],
     kind="conn2", where="board",
     desc="DC barrel plug 5.5 x 2.1 mm with pigtail, centre positive", mpn="generic")

# ----------------------------------------------------------------------------
# power path (terminal blocks / bolted lugs, NOT on the breadboard)
part("BT1", "Battery LiFePO4 8S, 25.6 V", [("+", "BAT+"), ("-", "BAT-")], kind="battery",
     buy=False, where="power", desc="LiFePO4 8S battery with BMS (have)")
two("F1", "Main fuse", "40 A", kind="fuse", where="power",
    desc="Fuse 40 A, 32 V DC min. (MIDI / maxi blade) + holder, within 20 cm of BAT+",
    mpn="Littelfuse MIDI 40 A 0498040")
part("S0", "Battery disconnect switch, >= 60 A DC", [(1, "IN"), (2, "OUT")], kind="switch_nc",
     where="power", desc="Battery isolator switch, >= 60 A continuous at 32 V DC (switches everything off)",
     mpn="generic battery isolator, removable key")
part("XP", "VBAT_F distribution (after fuse + switch)",
     [(1, "VBAT_F"), (2, "VBAT_F"), (3, "VBAT_F"), (4, "VBAT_F")], kind="bus", where="power",
     desc="Power distribution block / stud, 4 ways, 40 A", mpn="generic")
part("XN", "GND bus bar: the single star point",
     [(i, "GND") for i in range(1, 13)], kind="bus", where="power",
     desc="Ground bus bar, 12 ways, 40 A", mpn="generic")
part("XM", "VMOT distribution (after e-stop contactor)",
     [(1, "VMOT"), (2, "VMOT"), (3, "VMOT"), (4, "VMOT"), (5, "VMOT")], kind="bus",
     where="power", desc="Power distribution block / stud, 5 ways, 40 A", mpn="generic")
two("F2", "Always-on fuse", "5 A", kind="fuse", where="power",
    desc="Inline blade fuse holder + 5 A fuse (always-on branch: both converters)", mpn="generic ATO")
two("F3", "E-stop loop fuse", "5 A", kind="fuse", where="power",
    desc="Inline blade fuse holder + 5 A fuse (e-stop loop: contactor coil inrush + brakes)", mpn="generic ATO")
two("F7", "VMOT sense fuse", "1 A", kind="fuse", where="power",
    desc="Inline blade fuse holder + 1 A fuse (VMOT sense lead), at the bus bar", mpn="generic ATO")
two("F4", "Brake fuse", "3 A", kind="fuse", where="power",
    desc="Inline blade fuse holder + 3 A fuse (brake coils, e-stop sense), fed from the e-stop loop", mpn="generic ATO")
part("PS1", "DC-DC 24 V to 5 V 10 A (Daygreen B10-1224-05)",
     [("IN+", "+IN"), ("IN-", "-IN"), ("OUT+", "+OUT 5 V"), ("OUT-", "-OUT")], kind="dcdc",
     where="power", buy=False,
     desc="DC-DC converter 5 V 10 A, Daygreen B10-1224-05 (have; non-isolated, common negative)")
part("PS2", "DC-DC 8-40 V to 12 V 3 A (QIF-0840-12-36W)",
     [("IN+", "+IN red"), ("IN-", "-IN black"), ("OUT+", "+OUT yellow"), ("OUT-", "-OUT black")],
     kind="dcdc", where="power", buy=False,
     desc="DC-DC converter 12 V 3 A, QIF-0840-12-36W (have; non-isolated, common negative)")
part("X12", "12 V distribution terminal pair (+12 V row, 0 V row)",
     [x for i in range(1, 7) for x in ((f"+{i}", "+12V"), (f"-{i}", "0V"))],
     kind="bus", where="power",
     desc="Two terminal strips 6-way (+12 V and 0 V), Wago 221 or screw strip", mpn="generic")
for i in range(1, 5):
    part(f"CAM{i}", f"Camera {i}: IP module SSC377D + IMX335, fisheye",
         [("12V", "+12 V"), ("GND", "0 V"), ("ETH", "RJ45 10/100")], kind="camera",
         buy=False, where="vehicle",
         desc="5 MP IP camera module SigmaStar SSC377D + IMX335, CS fisheye lens, 12 V (have)")
two("F6", "Switch fuse", "1 A", kind="fuse", where="power",
    desc="Inline blade fuse holder + 1 A fuse (Ethernet switch)", mpn="generic ATO")
part("SW1", "Ethernet switch HORACO LG720S-4T1GT, 5 x gigabit, DIN rail",
     [("V+", "V+"), ("V-", "V-"), ("P1", "port 1"), ("P2", "port 2"), ("P3", "port 3"),
      ("P4", "port 4"), ("P5", "port 5 (uplink)")], kind="switch", where="vehicle", buy=False,
     desc="HORACO LG720S-4T1GT 5-port gigabit industrial switch (have)")
part("FAN1", "Fan 60 x 60 x 25 mm (12 V variant assumed)", [("+", "+12 V"), ("-", "0 V")],
     kind="conn2", buy=False, where="board", desc="60 mm case fan (ordered; voltage variant to confirm)")
part("ETH", "AI-64 Ethernet port (RJ45)", [("RJ45", "RJ45")], kind="conn1", buy=False,
     where="board", desc="AI-64 gigabit Ethernet port (have)")
part("S1", "E-stop mushroom button, NC contact", [(1, "NC"), (2, "NC")], kind="switch_nc",
     where="vehicle", desc="Emergency-stop mushroom button, latching, 1 NC contact rated DC-13 >= 3 A at 24 V DC "
          "(it switches the contactor coil and both brake coils: inductive DC)",
     mpn="22 mm e-stop with a DC-13 3 A contact block, e.g. Schneider XB4 + ZBE-102")
part("K1", "E-stop contactor 24 V coil, >= 50 A DC",
     [("A1", "COIL+"), ("A2", "COIL-"), ("1", "IN"), ("2", "OUT")], kind="contactor",
     where="power",
     desc="DC contactor, 24 V coil, contacts >= 50 A at 32 V DC (normally open)",
     mpn="TE EV200 (24 V coil) or Albright SW80: make rating >= 300 A for the capacitor inrush")
two("D1", "Coil flyback diode", "1N4007", a="A", b="K", kind="diode", where="power",
    desc="Diode 1N4007 across the contactor coil", mpn="1N4007")
two("D2", "TVS on the motor bus", "5KP30A", a="A", b="K", kind="tvs", where="power",
    desc="TVS diode 5 kW unidirectional, 30 V stand-off, axial", mpn="Littelfuse 5KP30A")
two("C1", "Bulk capacitor at left driver", "2200 uF 63 V", a="+", b="-", kind="cpol",
    where="power", desc="Electrolytic capacitor 2200 uF 63 V low-ESR", mpn="Panasonic FR / EEU-FR1J222")
two("C2", "Bulk capacitor at right driver", "2200 uF 63 V", a="+", b="-", kind="cpol",
    where="power", desc="Electrolytic capacitor 2200 uF 63 V low-ESR", mpn="Panasonic FR / EEU-FR1J222")

# ----------------------------------------------------------------------------
# motor drivers and motors
_bts = [(1, "RPWM"), (2, "LPWM"), (3, "R_EN"), (4, "L_EN"), (5, "R_IS"), (6, "L_IS"),
        (7, "VCC"), (8, "GND"), ("B+", "B+"), ("B-", "B-"), ("M+", "M+"), ("M-", "M-")]
part("M1", "BTS7960 module LEFT (IBT-2)", _bts, kind="bts7960", buy=False, where="power",
     desc="BTS7960 43 A H-bridge module (have)")
part("M2", "BTS7960 module RIGHT (IBT-2)", _bts, kind="bts7960", buy=False, where="power",
     desc="BTS7960 43 A H-bridge module (have)")
_mot = [("M+", "MOTOR+"), ("M-", "MOTOR-"), ("B+", "BRAKE+"), ("B-", "BRAKE-")]
part("MOT_L", "Left motor 24 V 250 W + brake", _mot, kind="motor", buy=False,
     where="vehicle", desc="Gear motor with electromagnetic brake (have)")
part("MOT_R", "Right motor 24 V 250 W + brake", _mot, kind="motor", buy=False,
     where="vehicle", desc="Gear motor with electromagnetic brake (have)")

# ----------------------------------------------------------------------------
# logic board: solderless breadboard (level 1) or soldered proto cape (level 2)
part("BB", "Supply rails of the logic board",
     [("5V", "+5V rail (SYS_5V)"), ("3V3", "+3V3 rail"), ("GND", "GND rail")],
     kind="rails", where="cape",
     desc="BeagleBone proto cape (2 x 46 stacking headers, 2.54 mm grid) for the soldered "
          "build (the breadboards for the logic tests are on hand)",
     mpn="BeagleBone Proto Cape (e.g. Adafruit 572)")

# level shifter 3.3 V -> 5 V, 8 channels, with output enable
part("U1", "SN74AHCT541N octal buffer, DIP-20 (level shifter)",
     [(1, "OE1#"), (2, "A1"), (3, "A2"), (4, "A3"), (5, "A4"), (6, "A5"), (7, "A6"),
      (8, "A7"), (9, "A8"), (10, "GND"), (11, "Y8"), (12, "Y7"), (13, "Y6"), (14, "Y5"),
      (15, "Y4"), (16, "Y3"), (17, "Y2"), (18, "Y1"), (19, "OE2#"), (20, "VCC")],
     kind="ahct541", where="cape",
     desc="Octal buffer / line driver, TTL inputs, 5 V, DIP-20 (+ DIP-20 socket)",
     mpn="TI SN74AHCT541N")
part("RN1", "8 x 10 k bussed network, SIP-9 (input pull-downs)",
     [(1, "COM")] + [(i, f"R{i-1}") for i in range(2, 10)], kind="rnet", value="8 x 10 k",
     where="cape", desc="Resistor network 8 x 10 k bussed, SIP-9", mpn="Bourns 4609X-101-103LF")
part("RN2", "8 x 10 k bussed network, SIP-9 (output pull-downs)",
     [(1, "COM")] + [(i, f"R{i-1}") for i in range(2, 10)], kind="rnet", value="8 x 10 k",
     where="cape", desc="Resistor network 8 x 10 k bussed, SIP-9", mpn="Bourns 4609X-101-103LF")
two("C3", "U1 decoupling", "100 nF", kind="c", where="cape",
    desc="Ceramic capacitor 100 nF 50 V X7R, 5 mm pitch", mpn="generic X7R")
two("C5", "5 V rail reservoir", "1000 uF 16 V", a="+", b="-", kind="cpol", where="cape", buy=False,
    desc="Electrolytic capacitor 1000 uF 16 V (have: 5 V / 12 V rails only, never on 24 V)")
# dead-man: retriggerable monostable, outputs enabled only while DRV_ARM toggles
part("U3", "CD74HCT123E dual retriggerable monostable, DIP-16 (dead-man)",
     [(1, "1A#"), (2, "1B"), (3, "1CLR#"), (4, "1Q#"), (5, "2Q"), (6, "2Cext"),
      (7, "2RCext"), (8, "GND"), (9, "2A#"), (10, "2B"), (11, "2CLR#"), (12, "2Q#"),
      (13, "1Q"), (14, "1Cext"), (15, "1RCext"), (16, "VCC")],
     kind="hct123", where="cape",
     desc="Dual retriggerable monostable, TTL inputs, 5 V, DIP-16 (+ DIP-16 socket)",
     mpn="TI CD74HCT123E")
two("R1", "DRV_ARM pull-down", "10 k", kind="r", where="cape", desc="Resistor 10 k 1/4 W 1 %", mpn="generic")
two("R2", "Dead-man timing resistor", "100 k", kind="r", where="cape", desc="Resistor 100 k 1/4 W 1 %", mpn="generic")
two("C6", "Dead-man timing capacitor", "220 nF", kind="c", where="cape",
    desc="Film capacitor 220 nF 63 V, 5 mm pitch (not Y5V/Z5U)", mpn="generic MKT")
two("C7", "U3 decoupling", "100 nF", kind="c", where="cape",
    desc="Ceramic capacitor 100 nF 50 V X7R, 5 mm pitch", mpn="generic X7R")
two("R3", "OE# pull-up to 5 V", "10 k", kind="r", where="cape", desc="Resistor 10 k 1/4 W 1 %", mpn="generic")

# brake drivers: HIGH-side P-MOSFET switch built from the parts the user has
# (IRF9540N + 2N3904).  U1 output high -> NPN on -> gate 12 V below VBRK -> brake released.
for q, qn, r, rgs, rg, d, side in (("Q1", "Q4", "R4", "R24", "R26", "D3", "left"),
                                   ("Q2", "Q5", "R5", "R25", "R27", "D4", "right")):
    part(q, f"IRF9540N P-MOSFET, TO-220 ({side} brake, high side)",
         [("G", "G"), ("D", "D"), ("S", "S")], kind="pmos", value="IRF9540N", where="cape", buy=False,
         desc="P-MOSFET IRF9540N TO-220 (have: read the marking; IRF9530 / IRF9630 also fit, "
              "IRF9610 does not)")
    part(qn, f"2N3904 NPN ({side} brake gate driver)", [("E", "E"), ("B", "B"), ("C", "C")],
         kind="npn", value="2N3904", where="cape", buy=False,
         desc="NPN small-signal transistor TO-92, 2N3904 or 2N2222A (have: transistor kit)")
    two(r, "Base resistor", "10 k", kind="r", where="cape", desc="Resistor 10 k 1/4 W 1 %", mpn="generic")
    two(rgs, "Gate-source resistor (holds the MOSFET off)", "10 k", kind="r", where="cape",
        desc="Resistor 10 k 1/4 W 1 %", mpn="generic")
    two(rg, "Gate divider resistor (VGS = half of VBRK)", "10 k", kind="r", where="cape",
        desc="Resistor 10 k 1/4 W 1 %", mpn="generic")
    two(d, f"Flyback diode, {side} brake", "UF4007", a="A", b="K", kind="diode", where="cape",
        desc="Ultrafast diode 1 A 1000 V", mpn="UF4007")

# e-stop sense
part("U2", "PC817 optocoupler, DIP-4 (e-stop sense)",
     [(1, "A"), (2, "K"), (3, "E"), (4, "C")], kind="opto", where="cape",
     desc="Optocoupler PC817 (CTR >= 50 %), DIP-4", mpn="Sharp PC817X / LTV-817")
two("R6", "Opto LED resistor", "10 k", kind="r", where="cape", desc="Resistor 10 k 1/2 W", mpn="generic")
two("D5", "LED reverse protection", "1N4148", a="A", b="K", kind="diode", where="cape",
    desc="Signal diode", mpn="1N4148")
two("R7", "Pull-up to 3V3", "10 k", kind="r", where="cape", desc="Resistor 10 k 1/4 W 1 %", mpn="generic")
two("C4", "Sense filter", "100 nF", kind="c", where="cape",
    desc="Ceramic capacitor 100 nF 50 V X7R, 5 mm pitch", mpn="generic X7R")

# current sense: one divider + filter + clamp per IS output
SENSE = [  # signal, connector pin on the cape, suffix
    ("IS_L_FWD", "J2.5", "10"), ("IS_L_REV", "J2.6", "11"),
    ("IS_R_FWD", "J3.5", "12"), ("IS_R_REV", "J3.6", "13"),
]
for sig, src, n in SENSE:
    # 820 R + 220 R = the burden of the IS current source (the module's own 1 k or 10 k
    # resistor is in parallel): max 7 mA x 0.94 k = 6.6 V at IS, x 0.21 = 1.4 V at the header
    two(f"R{n}A", f"{sig} divider top", "820 R", kind="r", where="cape",
        desc="Resistor 820 R 1/4 W 1 %", mpn="generic")
    two(f"R{n}B", f"{sig} divider bottom", "220 R", kind="r", where="cape",
        desc="Resistor 220 R 1/4 W 1 %", mpn="generic")
    two(f"C{n}", f"{sig} filter", "2.2 uF", kind="c", where="cape",
        desc="Ceramic capacitor 2.2 uF 25 V X7R, 5 mm pitch", mpn="generic X7R")
    two(f"D{n}", f"{sig} clamp: 2 x 1N4148 in series", "2 x 1N4148", a="A", b="K",
        kind="diode2", where="cape", desc="Signal diode (two in series per channel)", mpn="1N4148")
two("R20", "VBAT divider top", "180 k", kind="r", where="cape", desc="Resistor 180 k 1/4 W 1 %", mpn="generic")
two("R21", "VBAT divider bottom", "10 k", kind="r", where="cape", desc="Resistor 10 k 1/4 W 1 %", mpn="generic")
two("C20", "VBAT filter", "100 nF", kind="c", where="cape",
    desc="Ceramic capacitor 100 nF 50 V X7R, 5 mm pitch", mpn="generic X7R")
for r, what, v in (("R30", "GPS TX into the AI-64", "2.2 k"), ("R31", "AI-64 TX to GPS", "470 R"),
                   ("R32", "ELRS TX into the AI-64", "2.2 k"), ("R33", "AI-64 TX to ELRS", "470 R")):
    two(r, f"Series protection, {what}", v, kind="r", where="cape",
        desc=f"Resistor {v} 1/4 W", mpn="generic")
for r, side in (("R8", "left"), ("R9", "right")):
    two(r, f"Ground-loop limiter, {side} driver logic GND", "10 R", kind="r", where="cape",
        desc="Resistor 10 R 1/2 W flameproof (fusible)", mpn="generic metal film, fusible")
two("R22", "VMOT divider top", "180 k", kind="r", where="cape", desc="Resistor 180 k 1/4 W 1 %", mpn="generic")
two("R23", "VMOT divider bottom", "10 k", kind="r", where="cape", desc="Resistor 10 k 1/4 W 1 %", mpn="generic")
two("C21", "VMOT filter", "100 nF", kind="c", where="cape",
    desc="Ceramic capacitor 100 nF 50 V X7R, 5 mm pitch", mpn="generic X7R")

# connectors on the logic board (pin order of J2 / J3 = pin order of the IBT-2 header)
_drv = [(1, "RPWM"), (2, "LPWM"), (3, "R_EN"), (4, "L_EN"), (5, "R_IS"), (6, "L_IS"),
        (7, "VCC 5V"), (8, "GND")]
part("J2", "Cape header to the LEFT driver link, 1 x 8", _drv, kind="conn", where="cape",
     desc="Pin header 1 x 8, 2.54 mm + 8 leads (0.25 mm2, 10-20 cm) to the RJ45-TERM screw terminal",
     mpn="generic")
part("J3", "Cape header to the RIGHT driver link, 1 x 8", _drv, kind="conn", where="cape",
     desc="Pin header 1 x 8, 2.54 mm + 8 leads (0.25 mm2, 10-20 cm) to the RJ45-TERM screw terminal",
     mpn="generic")
# driver links: RJ45-TERM at both ends, standard Cat5e patch cable between. NOT ETHERNET.
# T568B pin -> signal: pairs 1-2 RPWM/R_EN, 3-6 LPWM/L_EN, 4-5 VCC/GND, 7-8 R_IS/L_IS
RJPIN = {1: 1, 2: 3, 3: 2, 4: 6, 5: 7, 6: 8, 7: 4, 8: 5}        # IBT-2 / J2 pin -> RJ45 pin
_rjl = {1: "1 RPWM", 2: "2 R_EN", 3: "3 LPWM", 4: "4 VCC 5V", 5: "5 GND", 6: "6 L_EN",
        7: "7 R_IS", 8: "8 L_IS"}
for ref, end, side in (("RJ1", "cape end", "LEFT"), ("RJ2", "driver end", "LEFT"),
                       ("RJ3", "cape end", "RIGHT"), ("RJ4", "driver end", "RIGHT")):
    part(ref, f"RJ45-TERM, {side} driver link, {end}: NOT ETHERNET (5 V + PWM)",
         [(RJPIN[k], _rjl[RJPIN[k]]) for k in range(1, 9)], kind="conn", where="power", buy=False,
         desc="Gravitech RJ45-TERM breakout (have, 4 pcs): DRIVER LINK, NOT ETHERNET: carries 5 V "
              "and PWM, never patch it into the switch, a camera or the AI-64. Label both jacks.")
part("J4", "Cape screw terminal, 6-way, 5.08 mm (24 V side)",
     [(1, "VBRK"), (2, "PGND"), (3, "BRK_L+"), (4, "BRK_R+"), (5, "VBAT_SNS"), (6, "VMOT_SNS")],
     kind="conn", where="cape", desc="PCB screw terminal 6-way, 5.08 mm (2 x 3-way)",
     mpn="Phoenix MKDS 1,5 or generic")
_uart = [(1, "5V"), (2, "GND"), (3, "TX>"), (4, "<RX")]
part("J6", "Cape connector GPS, 4-pin JST-XH", [(1, "5V"), (2, "GND"), (3, "to GPS RX"), (4, "from GPS TX")],
     kind="conn", where="cape", desc="JST-XH 4-pin header + housing + crimped leads", mpn="B4B-XH-A")
part("J7", "Cape connector ELRS, 4-pin JST-XH", [(1, "5V"), (2, "GND"), (3, "to RX1 RX"), (4, "from RX1 TX")],
     kind="conn", where="cape", desc="JST-XH 4-pin header + housing + crimped leads", mpn="B4B-XH-A")
_gy = [(1, "VCC"), (2, "GND"), (3, "SCL"), (4, "SDA"), (5, "XDA n.c."), (6, "XCL n.c."),
       (7, "AD0"), (8, "INT")]
part("J8", "Cape socket IMU 1, 1 x 8 female header (GY-521 pin order)", _gy, kind="conn",
     where="cape", desc="Female header 1 x 8, 2.54 mm (GY-521 plugs in)", mpn="generic")
# the user's purple 'I160 / 60S3' breakout: LSM6DS3 (seller listing; WHO_AM_I 0x69, TR-C 0x6A).
# right row: VIN 3V3 GND SCL SDA CS SAO; left row: OCS INT2 INT1 SCX SDX. No level shifters.
_ls = [(1, "VIN n.c."), (2, "3V3"), (3, "GND"), (4, "SCL = SPC"), (5, "SDA = SDI"), (6, "CS"),
       (7, "SAO = SDO"), (8, "OCS n.c."), (9, "INT2 n.c."), (10, "INT1"), (11, "SCX n.c."),
       (12, "SDX n.c.")]
part("J9", "Cape socket IMU 2, 1 x 7 female header (right row of the I160/60S3 breakout, SPI6)",
     _ls[:7], kind="conn", where="cape",
     desc="Female header 1 x 7, 2.54 mm (the breakout's right row VIN..SAO plugs in)", mpn="generic")
part("J13", "Cape pin for IMU 2 INT1 (short lead from the breakout's left row)", [(1, "INT1")],
     kind="conn", where="cape", desc="Single pin header + 3 cm lead to the breakout's INT1 pad",
     mpn="generic")
part("J10", "Cape connector compass, 4-pin header (I2C)",
     [(1, "3V3"), (2, "GND"), (3, "SCL"), (4, "SDA")], kind="conn", where="cape",
     desc="Pin header 1 x 4, 2.54 mm + 4-way lead 20-30 cm to the compass board", mpn="generic")

# sensors and radio
part("IMU1", "IMU 1: GY-521 MPU-6050, I2C 0x68", _gy, kind="imu", where="cape", buy=False,
     desc="GY-521 MPU-6050 breakout (have)")
part("IMU2", "IMU 2: LSM6DS3 breakout (I160/60S3 board) on SPI6", _ls, kind="imu", where="cape",
     buy=False, desc="Purple I160/60S3 breakout = LSM6DS3, used in SPI mode (have)")
part("MAG1", "Compass: Adafruit LSM6DSOX + LIS3MDL (I2C 0x1C / 0x6A)",
     [("VIN", "VIN"), ("GND", "GND"), ("SCL", "SCL"), ("SDA", "SDA")], kind="uartmod",
     where="vehicle", buy=False, desc="Adafruit 9-DoF LSM6DSOX + LIS3MDL breakout (have)")
part("GPS1", "u-blox GPS module (UART)", [("VCC", "5V"), ("GND", "GND"), ("TX", "TXD"), ("RX", "RXD")],
     kind="uartmod", buy=False, where="vehicle", desc="u-blox GPS module (have)")
part("RX1", "ExpressLRS receiver (MAVLink, 460800 baud)",
     [("5V", "5V"), ("GND", "GND"), ("TX", "TX"), ("RX", "RX")],
     kind="uartmod", buy=False, where="vehicle", desc="ExpressLRS receiver (have)")

# camera IMUs: one GY-LSM6DS3 per front camera on SPI6, star harness from the cape
_cj = [(1, "SCLK"), (2, "GND"), (3, "MISO"), (4, "MOSI"), (5, "3V3"), (6, "GND"), (7, "CS#"), (8, "INT1")]
for jc, side in (("J11", "LEFT"), ("J12", "RIGHT")):
    part(jc, f"Cape connector, {side} camera IMU, JST-XH 8 (NOT Ethernet)", _cj, kind="conn",
         where="cape", desc="JST-XH 8-pin header B8B-XH-A + housing + crimps (camera IMU harness)",
         mpn="JST B8B-XH-A")
for cj, imu, side, rr in (("CJ1", "IMU3", "LEFT", ("R46", "R47", "C30", "C31")),
                          ("CJ2", "IMU4", "RIGHT", ("R48", "R49", "C32", "C33"))):
    part(cj, f"{side} camera IMU carrier: JST-XH 8 socket", _cj, kind="conn", where="vehicle",
         desc="JST-XH 8-pin header + small proto board carrying the IMU breakout, R and C "
              "(on plastic standoffs on the camera bracket)", mpn="JST B8B-XH-A + proto board")
    part(imu, f"{side} front camera IMU: LSM6DS3 breakout, SPI", _ls, kind="imu", where="vehicle",
         buy=False, desc="Purple I160/60S3 breakout = LSM6DS3, SPI mode, powered on 3V3 (have)")
    two(rr[0], f"{side} camera IMU MISO series (source end)", "47 R", kind="r", where="vehicle",
        desc="Resistor 47 R 1/4 W", mpn="generic")
    two(rr[1], f"{side} camera IMU INT1 series (source end)", "47 R", kind="r", where="vehicle",
        desc="Resistor 47 R 1/4 W", mpn="generic")
    two(rr[2], f"{side} camera IMU bulk decoupling", "10 uF", kind="c", where="vehicle",
        desc="Ceramic capacitor 10 uF 16 V X5R/X7R", mpn="generic")
    two(rr[3], f"{side} camera IMU decoupling", "100 nF", kind="c", where="vehicle",
        desc="Ceramic capacitor 100 nF 50 V X7R", mpn="generic X7R")
for r, what in (("R40", "LEFT SCLK"), ("R41", "LEFT MOSI"), ("R42", "LEFT CS"),
                ("R43", "RIGHT SCLK"), ("R44", "RIGHT MOSI"), ("R45", "RIGHT CS")):
    two(r, f"Camera IMU {what} series, at the star split", "47 R", kind="r",
        where="cape", desc="Resistor 47 R 1/4 W", mpn="generic")

# ---- force joystick (stick side) and USB --------------------------------------------
for lc, ab in (("LC1", "A"), ("LC2", "B")):
    part(lc, f"Load cell {ab}, 2 kg bar, 4-wire (60 deg to the other)",
         [("E+", "E+ red"), ("E-", "E- black"), ("S+", "S+ green"), ("S-", "S- white")],
         kind="conn", where="vehicle", buy=False, desc="2 kg bar load cell, 4-wire (have)")
_hx = [("VCC", "VCC"), ("GND", "GND"), ("DT", "DT (DOUT)"), ("SCK", "SCK"), ("E+", "E+"),
       ("E-", "E-"), ("A+", "A+"), ("A-", "A-")]
for hx, ab in (("HX1", "A"), ("HX2", "B")):
    part(hx, f"HX711 board, cell {ab} (RATE pin to VCC = 80 SPS)", _hx, kind="conn",
         where="vehicle", buy=False,
         desc="HX711 load-cell ADC board, RATE set to 80 SPS (lift pin 15 / jumper); buy a second one "
              "if only one is on hand")
for rb, what in (("RB1", "cell A S+ to E+"), ("RB2", "cell A S- to E-"),
                 ("RB3", "cell B S+ to E+"), ("RB4", "cell B S- to E-")):
    two(rb, f"Burn-out resistor, {what}", "10 M", kind="r", where="vehicle",
        desc="Resistor 10 M 1/4 W (open signal wire -> input saturates -> fault)", mpn="generic")
part("U10", "ESP32-C3 board (SuperMini class), joystick controller",
     [("5V", "5V"), ("GND", "GND"), ("3V3", "3V3 out"), ("G0", "GPIO0 LED"), ("G1", "GPIO1 button"),
      ("G3", "GPIO3 grip sense"), ("G4", "GPIO4 HX SCK"), ("G5", "GPIO5 HX A DT"),
      ("G10", "GPIO10 HX B DT"), ("G6", "GPIO6 UART1 RX"), ("G7", "GPIO7 UART1 TX"),
      ("USB", "USB-C (GPIO18/19)")], kind="conn", where="vehicle", buy=False,
     desc="ESP32-C3 board (have)")
part("SW10", "Grip enable switch (hand on the grip = closed)", [(1, "COM"), (2, "NO")], kind="conn",
     where="vehicle", desc="Microswitch with lever, normally open, in the grip (enable / dead-man)",
     mpn="generic V-4 / KW11 microswitch")
part("SW11", "Mode button (FORWARD / BACK / PIVOT)", [(1, "1"), (2, "2")], kind="conn",
     where="vehicle", buy=False, desc="Push button, momentary (have)")
part("LED10", "Mode LED, WS2812 module at 3.3 V", [("VDD", "VDD"), ("GND", "GND"), ("DIN", "DIN")],
     kind="conn", where="vehicle", desc="WS2812B LED module (single), runs from 3.3 V", mpn="generic")
two("R50", "Grip sense series (protects an unpowered ESP32)", "10 k", kind="r",
    where="vehicle", desc="Resistor 10 k 1/4 W", mpn="generic")
_jc = [(1, "5V"), (2, "GND"), (3, "TX (to AI-64)"), (4, "RX (from AI-64)"), (5, "ENABLE"),
       (6, "3V3 for the grip switch")]
part("JS1", "Joystick connector at the stick, JST-XH 6", _jc, kind="conn", where="vehicle",
     desc="JST-XH 6-pin header + housing + crimps (stick end)", mpn="JST B6B-XH-A")
part("J14", "Cape connector, joystick, JST-XH 6", _jc, kind="conn", where="cape",
     desc="JST-XH 6-pin header + housing + crimps (cape end)", mpn="JST B6B-XH-A")
two("R51", "Joystick UART into the AI-64, series", "2.2 k", kind="r", where="cape",
    desc="Resistor 2.2 k 1/4 W", mpn="generic")
two("R52", "Joystick UART out of the AI-64, series", "470 R", kind="r", where="cape",
    desc="Resistor 470 R 1/4 W", mpn="generic")
two("R53", "JOY_ENABLE pull-down (open cable = released)", "10 k", kind="r", where="cape",
    desc="Resistor 10 k 1/4 W", mpn="generic")
# USB: powered hub on an AI-64 USB-A port
part("USBA", "AI-64 USB-A port (USB 3 host on the TUSB8041)", [("A", "USB-A")], kind="conn1",
     buy=False, where="board", desc="AI-64 USB-A port (have)")
part("HUB1", "Powered USB 2.0 hub, 4 ports, external 5 V input",
     [("UP", "upstream"), ("P1", "port 1"), ("P2", "port 2"), ("DC+", "5 V in"), ("DC-", "0 V")],
     kind="conn", where="vehicle",
     desc="USB 2.0 hub, 4 ports, external 5 V DC input (screw or barrel), charging-capable ports "
          "(USB 2.0 preferred: USB 3 traffic disturbs the GPS)", mpn="generic powered USB 2.0 hub")
two("F8", "USB hub fuse", "3 A", kind="fuse", where="power",
    desc="Inline blade fuse holder + 3 A fuse (USB hub and phone charging, from PS1)", mpn="generic ATO")
part("PHONE1", "Phone (USB tethering: RNDIS / CDC-NCM), voice + telemetry", [("USB", "USB-C")],
     kind="conn1", where="vehicle", buy=False, desc="Phone (have)")

# ----------------------------------------------------------------------------
# wires


@dataclass
class Wire:
    dia: str
    net: str
    a: str
    b: str
    color: str
    gauge: str = BRD
    note: str = ""


WIRES = []


def W(dia, net, a, b, color, gauge=BRD, note="", **kw):
    dia = kw.get("to", dia)
    for end in (a, b):
        ref, pid = end.split(".", 1)
        PARTS[ref].pin_label(pid)          # raises if unknown
    WIRES.append(Wire(dia, net, a, b, color, gauge, note))


def ai(signal):
    return "AI64." + BY_SIGNAL[signal].header


# ---- off-board power wiring ---------------------------------------------------
D = "1-battery"
W(D, "VBAT", "BT1.+", "F1.1", "RD", TRUNK, "fuse within 20 cm of the battery")
W(D, "VBAT_SW", "F1.2", "S0.1", "RD", TRUNK)
W(D, "VBAT_F", "S0.2", "XP.1", "RD", TRUNK, "off = whole chair dead, also the always-on branch")
W(D, "GND", "BT1.-", "XN.1", "BK", TRUNK)

D = "2-supply"      # always on: stays powered when the e-stop opens
W(D, "VBAT_F", "XP.3", "F2.1", "RD", AUX, "fuse holder at the bus bar, lead under 10 cm")
W(D, "VLOGIC", "F2.2", "PS1.IN+", "RD", AUX)
W(D, "GND", "XN.5", "PS1.IN-", "BK", AUX)
W(D, "+5V_IN", "PS1.OUT+", "JDC.+", "RD", AUX, "max. 50 cm; 5.0-5.2 V at the plug under load")
W(D, "0V_IN", "PS1.OUT-", "JDC.-", "BK", AUX)
W(D, "VLOGIC", "F2.2", "PS2.IN+", "RD", AUX)
W(D, "GND", "XN.9", "PS2.IN-", "BK", AUX)
W(D, "+12V", "PS2.OUT+", "X12.+1", "YE", AUX, "the converter limits at 3 A: no extra fuse")
W(D, "0V_12", "PS2.OUT-", "X12.-1", "BK", AUX)

D = "9-vision-network"
for i in range(1, 5):
    W(D, "+12V", f"X12.+{i+1}", f"CAM{i}.12V", "YE", AUX)
    W(D, "0V_12", f"X12.-{i+1}", f"CAM{i}.GND", "BK", AUX)
    W(D, f"ETH_CAM{i}", f"CAM{i}.ETH", f"SW1.P{i}", "GN", ETHC)
W(D, "VLOGIC", "F2.2", "F6.1", "RD", AUX)
W(D, "VSW", "F6.2", "SW1.V+", "RD", AUX, "24 V battery branch: check the switch label covers 20-30 V, else use +12 V")
W(D, "GND", "XN.10", "SW1.V-", "BK", AUX)
W(D, "+12V", "X12.+6", "FAN1.+", "YE", AUX)
W(D, "0V_12", "X12.-6", "FAN1.-", "BK", AUX)
W(D, "ETH_UPLINK", "SW1.P5", "ETH.RJ45", "BU", ETHC)

D = "3b-contactor"
W(D, "VBAT_F", "XP.2", "K1.1", "RD", TRUNK)
W(D, "VMOT", "K1.2", "XM.1", "OG", TRUNK)
D = "3a-estop-loop"
W(D, "VBAT_F", "XP.4", "F3.1", "RD", AUX, "fuse holder at the bus bar, lead under 10 cm")
W(D, "ESTOP_LOOP", "F3.2", "S1.1", "YE", AUX)
W(D, "K1_COIL", "S1.2", "K1.A1", "YE", AUX)
W(D, "GND", "K1.A2", "XN.6", "BK", AUX)
W(D, "K1_COIL", "K1.A1", "D1.K", "YE", JOIN, "diode on the coil terminals, band (cathode) to A1")
W(D, "GND", "K1.A2", "D1.A", "BK", JOIN)

D = "4-motor-power"
W(D, "VMOT", "XM.2", "M1.B+", "OG", PWR)
W(D, "VMOT", "XM.3", "M2.B+", "OG", PWR)
W(D, "GND", "XN.2", "M1.B-", "BK", PWR)
W(D, "GND", "XN.3", "M2.B-", "BK", PWR)
W(D, "VMOT", "XM.4", "D2.K", "OG", AUX, "TVS on the bus bars, leads under 5 cm, band (cathode) to VMOT")
W(D, "GND", "XN.4", "D2.A", "BK", AUX)
W(D, "VMOT", "M1.B+", "C1.+", "OG", JOIN, "capacitor in the driver's B+ / B- screw terminals")
W(D, "GND", "M1.B-", "C1.-", "BK", JOIN)
W(D, "VMOT", "M2.B+", "C2.+", "OG", JOIN, "capacitor in the driver's B+ / B- screw terminals")
W(D, "GND", "M2.B-", "C2.-", "BK", JOIN)
W(D, "MOT_L_P", "M1.M+", "MOT_L.M+", "BU", PWR)
W(D, "MOT_L_N", "M1.M-", "MOT_L.M-", "WH", PWR)
W(D, "MOT_R_P", "M2.M+", "MOT_R.M+", "BU", PWR)
W(D, "MOT_R_N", "M2.M-", "MOT_R.M-", "WH", PWR)

# ---- 2 motor drive logic -----------------------------------------------------
D = "b-motor-drive"
_ch = [  # U1 in, U1 out, signal, 5 V net, destination(s), colour
    (2, 18, "PWM_L_FWD", "L_RPWM", ["J2.1"], "YE"),
    (3, 17, "PWM_L_REV", "L_LPWM", ["J2.2"], "GN"),
    (4, 16, "EN_L", "EN_LEFT", ["J2.3", "J2.4"], "BU"),
    (5, 15, "PWM_R_FWD", "R_RPWM", ["J3.1"], "YE"),
    (6, 14, "PWM_R_REV", "R_LPWM", ["J3.2"], "GN"),
    (7, 13, "EN_R", "EN_RIGHT", ["J3.3", "J3.4"], "BU"),
    (8, 12, "BRAKE_L", "BRK_L_5V", [], "VT"),
    (9, 11, "BRAKE_R", "BRK_R_5V", [], "GY"),
]
for i, (pin_in, pin_out, sig, net5, dests, col) in enumerate(_ch):
    W(D, sig, ai(sig), f"U1.{pin_in}", col)
    W(D, sig, f"U1.{pin_in}", f"RN1.{i+2}", col, JOIN, "RN1 pins 2-9 beside U1 pins 2-9")
    W(D, net5, f"U1.{pin_out}", f"RN2.{i+2}", col, JOIN, "RN2 pins 2-9 beside U1 pins 11-18")
    for dst in dests[:1]:
        W(D, net5, f"U1.{pin_out}", dst, col)
    for dst in dests[1:]:
        W(D, net5, dests[0], dst, col, JOIN, "R_EN and L_EN bridged at the connector")
W(D, "GND", "RN1.1", "BB.GND", "BK")
W(D, "GND", "RN2.1", "BB.GND", "BK")
W(D, "+5V", "U1.20", "BB.5V", "RD")
W(D, "GND", "U1.10", "BB.GND", "BK")
W(D, "+5V", "U1.20", "C3.1", "RD", JOIN, "across U1 pins 20 / 10, shortest leads")
W(D, "GND", "U1.10", "C3.2", "BK", JOIN)
W(D, "+5V", "BB.5V", "C5.+", "RD")
W(D, "GND", "BB.GND", "C5.-", "BK")
# dead-man U3: rising edges on DRV_ARM keep 1Q# low = U1 enabled; timeout 0.45 x 100 k x 220 nF = 10 ms (8.6-11.2 ms)
W(D, "DRV_ARM", ai("DRV_ARM"), "U3.2", "OG")
W(D, "DRV_ARM", "U3.2", "R1.1", "OG", JOIN)
W(D, "GND", "R1.2", "BB.GND", "BK")
W(D, "GND", "U3.1", "BB.GND", "BK")
W(D, "+5V", "U3.3", "BB.5V", "RD")
W(D, "+5V", "U3.16", "BB.5V", "RD")
W(D, "GND", "U3.8", "BB.GND", "BK")
W(D, "+5V", "U3.16", "C7.1", "RD", JOIN, "across U3 pins 16 / 8")
W(D, "GND", "U3.8", "C7.2", "BK", JOIN)
W(D, "DM_C", "U3.14", "C6.1", "GY", JOIN)
W(D, "DM_RC", "U3.15", "C6.2", "VT", JOIN)
W(D, "DM_RC", "U3.15", "R2.1", "VT", JOIN)
W(D, "+5V", "R2.2", "BB.5V", "RD")
W(D, "GND", "U3.9", "BB.GND", "BK", BRD, "unused half held in reset")
W(D, "GND", "U3.10", "U3.9", "BK", JOIN)
W(D, "GND", "U3.11", "U3.10", "BK", JOIN)
W(D, "OE_N", "U3.4", "U1.1", "WH")
W(D, "OE_N", "U1.1", "U1.19", "WH")
W(D, "OE_N", "U1.19", "R3.1", "WH", JOIN)
W(D, "+5V", "R3.2", "BB.5V", "RD")
# rails from the AI-64 headers
W(D, "+5V", "AI64.P9_7", "BB.5V", "RD")
W(D, "+5V", "AI64.P9_8", "BB.5V", "RD")
W(D, "GND", "AI64.P9_1", "BB.GND", "BK")
W(D, "GND", "AI64.P9_2", "BB.GND", "BK")
W(D, "GND", "AI64.P8_1", "BB.GND", "BK")
W(D, "GND", "AI64.P8_2", "BB.GND", "BK")
# driver logic supply + ribbon cables to the drivers
W(D, "+5V", "BB.5V", "J2.7", "RD")
W(D, "GND", "BB.GND", "R8.1", "BK")
W(D, "L_DRV_GND", "R8.2", "J2.8", "BK", BRD, "10 R limits a fault current through the driver-link ground")
W(D, "+5V", "BB.5V", "J3.7", "RD")
W(D, "GND", "BB.GND", "R9.1", "BK")
W(D, "R_DRV_GND", "R9.2", "J3.8", "BK", BRD, "10 R limits a fault current through the driver-link ground")
_t568b = {1: "WHOG", 2: "OG", 3: "WHGN", 4: "BU", 5: "WHBU", 6: "GN", 7: "WHBN", 8: "BN"}
_ribnet = {"J2": ["L_RPWM", "L_LPWM", "EN_LEFT", "EN_LEFT", "IS_L_FWD_RAW", "IS_L_REV_RAW", "+5V", "L_DRV_GND"],
           "J3": ["R_RPWM", "R_LPWM", "EN_RIGHT", "EN_RIGHT", "IS_R_FWD_RAW", "IS_R_REV_RAW", "+5V", "R_DRV_GND"]}
for j, rc, rd, m in (("J2", "RJ1", "RJ2", "M1"), ("J3", "RJ3", "RJ4", "M2")):
    for k in range(1, 9):
        net, p, col = _ribnet[j][k - 1], RJPIN[k], _t568b[RJPIN[k]]
        W("5a-link-cape-end", net, f"{j}.{k}", f"{rc}.{p}", col, LEAD)
        W("patch-cable", net, f"{rc}.{p}", f"{rd}.{p}", col, CAT)      # straight cable: not drawn
        W("5b-link-driver-end", net, f"{rd}.{p}", f"{m}.{k}", col, LEAD,
          "female Dupont leads onto the IBT-2 header, max. 20 cm")

# ---- 3 brakes + e-stop sense -------------------------------------------------
D = "b-brakes-estop"
W("3a-estop-loop", "K1_COIL", "K1.A1", "F4.1", "YE", AUX, "brake supply taken after the e-stop button: S1 cuts it directly")
W("6-brakes", "VBRK", "F4.2", "J4.1", "PK", AUX, "brake supply from the e-stop loop (sheet 3a) into the cape")
W("6-brakes", "GND", "XN.7", "J4.2", "BK", AUX, "ground bond of the logic board; carries no brake current")
W(D, "GND", "J4.2", "BB.GND", "BK", BRD, "the bond between power ground and logic ground on the cape")
for q, qn, r, rgs, rg, d, mot, net5, n, jp, xn in (
        ("Q1", "Q4", "R4", "R24", "R26", "D3", "MOT_L", "BRK_L_5V", "L", 3, 11),
        ("Q2", "Q5", "R5", "R25", "R27", "D4", "MOT_R", "BRK_R_5V", "R", 4, 12)):
    u1pin = 12 if n == "L" else 11
    col = "VT" if n == "L" else "GY"
    W(D, net5, f"U1.{u1pin}", f"{r}.1", col)
    W(D, f"BRK_{n}_B", f"{r}.2", f"{qn}.B", col, JOIN)
    W(D, "GND", f"{qn}.E", "BB.GND", "BK")
    W(D, f"BRK_{n}_C", f"{qn}.C", f"{rg}.1", "WH", JOIN)
    W(D, f"GATE_{n}", f"{rg}.2", f"{q}.G", "WH", JOIN)
    W(D, f"GATE_{n}", f"{q}.G", f"{rgs}.1", "WH", JOIN)
    W(D, "VBRK", f"{rgs}.2", f"{q}.S", "PK", JOIN)
    W(D, "VBRK", f"{q}.S", "J4.1", "PK", BRD, "source to VBRK")
    W(D, f"BRK_{n}_SW", f"{q}.D", f"J4.{jp}", "BN", BRD, "switched +24 V to the brake")
    W(D, f"BRK_{n}_SW", f"J4.{jp}", f"{d}.K", "BN", JOIN, "band (cathode) to the switched +")
    W(D, "GND", f"{d}.A", "J4.2", "BK")
    W("6-brakes", f"BRK_{n}_SW", f"J4.{jp}", f"{mot}.B+", "BN", AUX)
    W("6-brakes", "GND", f"{mot}.B-", f"XN.{xn}", "BK", AUX, "brake current returns straight to the bus bar")
# e-stop sense
W(D, "VBRK", "J4.1", "R6.1", "PK")
W(D, "OPTO_A", "R6.2", "U2.1", "PK", JOIN)
W(D, "OPTO_A", "U2.1", "D5.K", "PK", JOIN, "band (cathode) to U2 pin 1")
W(D, "GND", "U2.2", "D5.A", "BK", JOIN)
W(D, "GND", "U2.2", "J4.2", "BK")
W(D, "GND", "U2.3", "BB.GND", "BK")
W(D, "ESTOP_SENSE", "U2.4", ai("ESTOP_SENSE"), "WH")
W(D, "ESTOP_SENSE", "U2.4", "R7.1", "WH", JOIN)
W(D, "+3V3", "R7.2", "BB.3V3", "OG")
W(D, "ESTOP_SENSE", "U2.4", "C4.1", "WH", JOIN)
W(D, "GND", "C4.2", "BB.GND", "BK")
W(D, "+3V3", "AI64.P9_3", "BB.3V3", "OG")
W(D, "+3V3", "AI64.P9_4", "BB.3V3", "OG")

# ---- 4 current + voltage sense ----------------------------------------------
D = "b-sense"
_cols = {"IS_L_FWD": "YE", "IS_L_REV": "GN", "IS_R_FWD": "BU", "IS_R_REV": "VT"}
for sig, src, n in SENSE:
    c = _cols[sig]
    W(D, f"{sig}_RAW", src, f"R{n}A.1", c)
    W(D, sig, f"R{n}A.2", f"R{n}B.1", c, JOIN)
    W(D, sig, f"R{n}A.2", f"C{n}.1", c, JOIN)
    W(D, sig, f"R{n}A.2", f"D{n}.A", c, JOIN, "anode end of the diode pair")
    W(D, sig, f"R{n}A.2", ai(sig), c)
    W(D, "GND", f"R{n}B.2", "BB.GND", "BK")
    W(D, "GND", f"C{n}.2", "BB.GND", "BK")
    W(D, "GND", f"D{n}.K", "BB.GND", "BK")
W("2-supply", "VLOGIC", "F2.2", "J4.5", "RD", AUX, "battery voltage sense, after the 5 A fuse")
W(D, "VLOGIC", "J4.5", "R20.1", "RD")
W("6-brakes", "VMOT", "XM.5", "F7.1", "OG", AUX, "fuse at the bus bar")
W("6-brakes", "VMOT_SNS", "F7.2", "J4.6", "OG", AUX)
W(D, "VMOT_SNS", "J4.6", "R22.1", "OG")
W(D, "VMOT_SENSE", "R22.2", "R23.1", "GY", JOIN)
W(D, "VMOT_SENSE", "R22.2", "C21.1", "GY", JOIN)
W(D, "VMOT_SENSE", "R22.2", ai("VMOT_SENSE"), "GY")
W(D, "GND", "R23.2", "BB.GND", "BK")
W(D, "GND", "C21.2", "BB.GND", "BK")
W(D, "VBAT_SENSE", "R20.2", "R21.1", "WH", JOIN)
W(D, "VBAT_SENSE", "R20.2", "C20.1", "WH", JOIN)
W(D, "VBAT_SENSE", "R20.2", ai("VBAT_SENSE"), "WH")
W(D, "GND", "R21.2", "BB.GND", "BK")
W(D, "GND", "C20.2", "BB.GND", "BK")
W(D, "GND", "AI64.P9_34", "BB.GND", "BK", BRD, "ADC ground reference, lands next to the dividers")

# ---- 5 sensors ---------------------------------------------------------------
D = "b-sensors"
_i1 = ["+3V3", "GND", "I2C_SCL", "I2C_SDA", None, None, "GND", "IMU1_INT"]
_i2 = [None, "+3V3", "GND", "SPI6_SCK", "SPI6_MOSI", "IMU2_CS", "SPI6_MISO"]
_src = {"+3V3": "BB.3V3", "GND": "BB.GND"}
_colr = {"+3V3": "OG", "GND": "BK", "I2C_SCL": "YE", "I2C_SDA": "GN", "SPI6_SCK": "YE",
         "SPI6_MOSI": "GN", "SPI6_MISO": "BU", "IMU2_CS": "VT"}
for imu, j, nets_ in (("IMU1", "J8", _i1), ("IMU2", "J9", _i2)):
    for k in range(len(nets_)):
        n_ = nets_[k]
        if not n_:
            continue
        note_ = ("AD0 low = address 0x68" if (imu == "IMU1" and k == 6) else
                 "3V3 pin, not VIN: bypasses the breakout's regulator" if (imu == "IMU2" and k == 1) else "")
        W(D, n_, _src.get(n_) or ai(n_), f"{j}.{k+1}", _colr.get(n_, "GY"), BRD, note_)
        W(D, n_, f"{j}.{k+1}", f"{imu}.{k+1}", _colr.get(n_, "GY"), PLUG, to="7-sensors")
W(D, "IMU2_INT", ai("IMU2_INT"), "J13.1", "GY")
W(D, "IMU2_INT", "J13.1", "IMU2.10", "GY", LEAD, "3 cm lead to the INT1 pad of the left row", to="7-sensors")
# camera IMU harnesses: star from the cape, 47 R at the source end of every line
_t568 = {1: "WHOG", 2: "OG", 3: "WHGN", 4: "BU", 5: "WHBU", 6: "GN", 7: "WHBN", 8: "BN"}
for jc, cj, imu, side, (rs_, rm_, rc_), (rmi, rin, cb, cd), cs, irq in (
        ("J11", "CJ1", "IMU3", "L", ("R40", "R41", "R42"), ("R46", "R47", "C30", "C31"),
         "CAMIMU_L_CS", "CAMIMU_L_INT"),
        ("J12", "CJ2", "IMU4", "R", ("R43", "R44", "R45"), ("R48", "R49", "C32", "C33"),
         "CAMIMU_R_CS", "CAMIMU_R_INT")):
    C = "10-camera-imu"
    pre = f"CAM{side}"
    # cape side
    W(D, "SPI6_SCK", ai("SPI6_SCK"), f"{rs_}.1", "YE", BRD, "star split: one resistor per branch")
    W(D, f"{pre}_SCK", f"{rs_}.2", f"{jc}.1", "YE", JOIN)
    W(D, "SPI6_MOSI", ai("SPI6_MOSI"), f"{rm_}.1", "GN")
    W(D, f"{pre}_MOSI", f"{rm_}.2", f"{jc}.4", "GN", JOIN)
    W(D, cs, ai(cs), f"{rc_}.1", "VT")
    W(D, f"{pre}_CS", f"{rc_}.2", f"{jc}.7", "VT", JOIN)
    W(D, "SPI6_MISO", ai("SPI6_MISO"), f"{jc}.3", "BU", BRD, "no resistor here: MISO's resistor sits at the IMU")
    W(D, irq, ai(irq), f"{jc}.8", "GY")
    W(D, "+3V3", "BB.3V3", f"{jc}.5", "OG")
    W(D, "GND", "BB.GND", f"{jc}.2", "BK")
    W(D, "GND", "BB.GND", f"{jc}.6", "BK")
    # harness, 0.7 m Cat5e, pin k = conductor k (T568B colours)
    netk = {1: f"{pre}_SCK", 2: "GND", 3: "SPI6_MISO", 4: f"{pre}_MOSI", 5: "+3V3", 6: "GND",
            7: f"{pre}_CS", 8: irq}
    for k in range(1, 9):
        W(C, netk[k], f"{jc}.{k}", f"{cj}.{k}", _t568[k], CATH,
          "0.7 m, pairs 1-2 SCLK/GND, 3-6 MISO/GND, 4-5 MOSI/3V3, 7-8 CS/INT1" if k == 1 else "")
    # camera end (IMU carrier): a small proto board, see board-links.md and the KiCad sheet
    C = "b-camera-imu-carrier"
    W(C, f"{pre}_SCK", f"{cj}.1", f"{imu}.4", "YE", LEAD)
    W(C, f"{pre}_MOSI", f"{cj}.4", f"{imu}.5", "GN", LEAD)
    W(C, f"{pre}_CS", f"{cj}.7", f"{imu}.6", "VT", LEAD, "CS low = SPI mode")
    W(C, "SPI6_MISO", f"{cj}.3", f"{rmi}.2", "BU", LEAD)
    W(C, f"{pre}_MISO_IMU", f"{rmi}.1", f"{imu}.7", "BU", JOIN)
    W(C, irq, f"{cj}.8", f"{rin}.2", "GY", LEAD)
    W(C, f"{pre}_INT_IMU", f"{rin}.1", f"{imu}.10", "GY", JOIN)
    W(C, "+3V3", f"{cj}.5", f"{imu}.2", "OG", LEAD, "3V3 pin, not VIN")
    W(C, "GND", f"{cj}.2", f"{imu}.3", "BK", LEAD)
    W(C, "GND", f"{cj}.6", f"{imu}.3", "BK", LEAD)
    W(C, "+3V3", f"{imu}.2", f"{cb}.1", "OG", JOIN, "10 uF + 100 nF right at the IMU pins")
    W(C, "GND", f"{imu}.3", f"{cb}.2", "BK", JOIN)
    W(C, "+3V3", f"{imu}.2", f"{cd}.1", "OG", JOIN)
    W(C, "GND", f"{imu}.3", f"{cd}.2", "BK", JOIN)
W(D, "+3V3", "BB.3V3", "J10.1", "OG")
W(D, "GND", "BB.GND", "J10.2", "BK")
W(D, "I2C_SCL", ai("I2C_SCL"), "J10.3", "YE")
W(D, "I2C_SDA", ai("I2C_SDA"), "J10.4", "GN")
for k, (pid, col) in enumerate((("VIN", "OG"), ("GND", "BK"), ("SCL", "YE"), ("SDA", "GN"))):
    W(D, ["+3V3", "GND", "I2C_SCL", "I2C_SDA"][k], f"J10.{k+1}", f"MAG1.{pid}", col, LEAD,
      "20-30 cm, twisted; compass away from motors and battery cables", to="7-sensors")
W(D, "+5V", "BB.5V", "J6.1", "RD")
W(D, "GND", "BB.GND", "J6.2", "BK")
W(D, "GPS_TX", ai("GPS_TX"), "R31.1", "YE")
W(D, "GPS_RXD", "R31.2", "J6.3", "YE")
W(D, "GPS_TXD", "J6.4", "R30.1", "GN")
W(D, "GPS_RX", "R30.2", ai("GPS_RX"), "GN")
W(D, "+5V", "J6.1", "GPS1.VCC", "RD", LEAD, to="8-radio")
W(D, "GND", "J6.2", "GPS1.GND", "BK", LEAD, to="8-radio")
W(D, "GPS_RXD", "J6.3", "GPS1.RX", "YE", LEAD, to="8-radio")
W(D, "GPS_TXD", "J6.4", "GPS1.TX", "GN", LEAD, to="8-radio")

# ---- 6 radio -----------------------------------------------------------------
# ---- joystick ----------------------------------------------------------------------
D = "b-joystick"
W(D, "JOY_RX", ai("JOY_RX"), "R51.2", "GN")
W(D, "JOY_RXL", "R51.1", "J14.3", "GN", JOIN)
W(D, "JOY_TX", ai("JOY_TX"), "R52.1", "YE")
W(D, "JOY_TXL", "R52.2", "J14.4", "YE", JOIN)
W(D, "JOY_ENABLE", ai("JOY_ENABLE"), "J14.5", "VT")
W(D, "JOY_ENABLE", "J14.5", "R53.1", "VT", JOIN)
W(D, "GND", "R53.2", "BB.GND", "BK")
W(D, "+5V", "BB.5V", "J14.1", "RD")
W(D, "GND", "BB.GND", "J14.2", "BK")
W(D, "+3V3", "BB.3V3", "J14.6", "OG")
K = "11b-joystick-cable"
for k, col, net in ((1, "RD", "+5V"), (2, "BK", "GND"), (3, "GN", "JOY_RXL"), (4, "YE", "JOY_TXL"),
                    (5, "VT", "JOY_ENABLE"), (6, "OG", "+3V3")):
    W(K, net, f"J14.{k}", f"JS1.{k}", col, JOYC, "1-2 m, 6 x 0.25 mm2, JST-XH 6 both ends" if k == 1 else "")
J = "11c-joystick-controller"
W(J, "+5V", "JS1.1", "U10.5V", "RD", LEAD, "the stick's ONLY supply (USB brings no VBUS)")
W(J, "GND", "JS1.2", "U10.GND", "BK", LEAD)
W(J, "JOY_RXL", "JS1.3", "U10.G7", "GN", LEAD, "ESP32 TX")
W(J, "JOY_TXL", "JS1.4", "U10.G6", "YE", LEAD, "ESP32 RX")
W("11d-joystick-grip", "+3V3", "JS1.6", "SW10.1", "OG", LEAD, "3V3 from the CAPE: enable works with the ESP32 dead")
W("11d-joystick-grip", "JOY_ENABLE", "SW10.2", "JS1.5", "VT", LEAD)
W("11d-joystick-grip", "JOY_ENABLE", "SW10.2", "R50.1", "VT", JOIN)
W("11d-joystick-grip", "JOY_EN_ESP", "R50.2", "U10.G3", "VT", LEAD)
W(J, "JOY_BTN", "U10.G1", "SW11.1", "WH", LEAD, "internal pull-up, button to GND")
W(J, "GND", "SW11.2", "U10.GND", "BK", LEAD)
W(J, "JOY_LED", "U10.G0", "LED10.DIN", "GY", LEAD)
W(J, "ESP_3V3", "U10.3V3", "LED10.VDD", "OG", LEAD)
W(J, "GND", "LED10.GND", "U10.GND", "BK", LEAD)
W(J, "HX_SCK", "U10.G4", "HX1.SCK", "YE", LEAD, "one SCK for both HX711")
W(J, "HX_SCK", "U10.G4", "HX2.SCK", "YE", LEAD)
W(J, "HX_A_DT", "HX1.DT", "U10.G5", "GN", LEAD)
W(J, "HX_B_DT", "HX2.DT", "U10.G10", "BU", LEAD)
W(J, "ESP_3V3", "U10.3V3", "HX1.VCC", "OG", LEAD, "HX711 at 3.3 V: DOUT is 3.3 V logic")
W(J, "ESP_3V3", "U10.3V3", "HX2.VCC", "OG", LEAD)
W(J, "GND", "HX1.GND", "U10.GND", "BK", LEAD)
W(J, "GND", "HX2.GND", "U10.GND", "BK", LEAD)
for lc, hx, ra, rb in (("LC1", "HX1", "RB1", "RB2"), ("LC2", "HX2", "RB3", "RB4")):
    n = lc[-1]
    L = "11a-joystick-cells"
    W(L, f"LC{n}_EP", f"{lc}.E+", f"{hx}.E+", "RD", LEAD,
      "cell wires straight to the HX711 board; 10 M burn-out resistors soldered on its terminals")
    W(L, f"LC{n}_EM", f"{lc}.E-", f"{hx}.E-", "BK", LEAD)
    W(L, f"LC{n}_SP", f"{lc}.S+", f"{hx}.A+", "GN", LEAD)
    W(L, f"LC{n}_SM", f"{lc}.S-", f"{hx}.A-", "WH", LEAD)
    B = "b-joystick-stick"
    W(B, f"LC{n}_SP", f"{hx}.A+", f"{ra}.1", "GN", JOIN, "10 M across A+ / E+ on the HX711 terminals")
    W(B, f"LC{n}_EP", f"{ra}.2", f"{hx}.E+", "RD", JOIN)
    W(B, f"LC{n}_SM", f"{hx}.A-", f"{rb}.1", "WH", JOIN, "10 M across A- / E- on the HX711 terminals")
    W(B, f"LC{n}_EM", f"{rb}.2", f"{hx}.E-", "BK", JOIN)
# ---- USB ---------------------------------------------------------------------------
U = "12-usb"
W(U, "USB_UP", "USBA.A", "HUB1.UP", "GY", USB)
W(U, "USB_ESP", "HUB1.P1", "U10.USB", "GY", USBD, "data-only: NO VBUS into the stick")
W(U, "USB_PHONE", "HUB1.P2", "PHONE1.USB", "GY", USB, "phone charges here and tethers to the AI-64")
W(U, "+5V_IN", "PS1.OUT+", "F8.1", "RD", AUX)
W(U, "+5V_HUB", "F8.2", "HUB1.DC+", "RD", AUX, "own pair from PS1, not via the AI-64")
W(U, "0V_IN", "PS1.OUT-", "HUB1.DC-", "BK", AUX)

D = "b-radio"
W(D, "+5V", "BB.5V", "J7.1", "RD")
W(D, "GND", "BB.GND", "J7.2", "BK")
W(D, "ELRS_TX", ai("ELRS_TX"), "R33.1", "YE")
W(D, "ELRS_RXD", "R33.2", "J7.3", "YE")
W(D, "ELRS_TXD", "J7.4", "R32.1", "GN")
W(D, "ELRS_RX", "R32.2", ai("ELRS_RX"), "GN")
W(D, "+5V", "J7.1", "RX1.5V", "RD", LEAD, to="8-radio")
W(D, "GND", "J7.2", "RX1.GND", "BK", LEAD, to="8-radio")
W(D, "ELRS_RXD", "J7.3", "RX1.RX", "YE", LEAD, to="8-radio")
W(D, "ELRS_TXD", "J7.4", "RX1.TX", "GN", LEAD, to="8-radio")

# off-board wiring diagrams (WireViz)
DIAGRAMS = {
    "1-battery": "1  Battery, main fuse, disconnect switch and the two bus bars",
    "2-supply": "2  Always-on supply: 5 V and 12 V converters, AI-64 power, battery sense",
    "3a-estop-loop": "3a  E-stop loop: button, contactor coil, brake supply",
    "3b-contactor": "3b  E-stop contactor: VBAT_F to VMOT",
    "4-motor-power": "4  Motor power: VMOT bus, BTS7960 drivers, motors",
    "5a-link-cape-end": "5a  Driver links, cape end: J2 / J3 to RJ45-TERM RJ1 / RJ3 (NOT ETHERNET). RJ1-RJ2 and RJ3-RJ4: straight Cat5e patch cable",
    "5b-link-driver-end": "5b  Driver links, driver end: RJ45-TERM RJ2 / RJ4 to the BTS7960 headers (NOT ETHERNET)",
    "6-brakes": "6  Brakes: 24 V brake supply, logic board J4, brake coils",
    "7-sensors": "7  Sensors: IMU sockets J8 / J9 + J13, compass connector J10",
    "8-radio": "8  GPS on J6 and ExpressLRS receiver on J7",
    "9-vision-network": "9  Vision and network: 12 V distribution, 4 cameras, Ethernet switch",
    "11a-joystick-cells": "11a  Joystick: 2 load cells (60 deg apart) to 2 x HX711 (80 SPS); 10 M burn-out resistors on the HX711 terminals",
    "11c-joystick-controller": "11c  Joystick controller: HX711 boards, ESP32-C3, grip enable, mode button, LED, stick connector JS1",
    "11b-joystick-cable": "11b  Joystick cable: stick JS1 to cape J14 (6 cores)",
    "11d-joystick-grip": "11d  Joystick grip enable: switch fed with 3V3 from the cape, sensed by the R5F (JS1.5) and the ESP32 (via 10 k)",
    "12-usb": "12  USB: powered USB 2.0 hub on an AI-64 USB-A port (fed from PS1 via F8), ESP32-C3 data-only, phone tethering",
    "10-camera-imu": "10  Front camera IMU harnesses: cape J11 / J12 to the IMU carriers CJ1 / CJ2, 0.7 m Cat5e, star from the cape (NOT Ethernet; no pull-down on SCLK = P9_22)",
}
# on-board function groups (schematic sheets, cape placement, link tables)
BOARD_GROUPS = {
    "b-motor-drive": "Level shifter, dead-man and driver connectors",
    "b-brakes-estop": "Brake drivers and e-stop sense",
    "b-sense": "Current and battery voltage sense",
    "b-sensors": "IMU sockets and GPS connector",
    "b-radio": "ExpressLRS connector",
    "b-joystick": "Joystick connector J14 and its resistors",
    "b-joystick-stick": "Joystick: burn-out resistors on the HX711 boards (stick side)",
    "b-camera-imu-carrier": "Camera IMU carriers (one small proto board per front camera)",
}


# ----------------------------------------------------------------------------
# nets: connected components of the wire graph


def nets():
    """-> {net name: sorted list of 'REF.pin'}; checks one name per component."""
    parent = {}

    def find(x):
        parent.setdefault(x, x)
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    for w in WIRES:
        parent[find(w.a)] = find(w.b)
    # bus bars: all pins of the part are one node
    for p in PARTS.values():
        if p.kind == "bus":
            first = {}
            for pid, lab in p.pins:
                node = f"{p.ref}.{pid}"
                if lab in first:
                    parent[find(first[lab])] = find(node)
                else:
                    first[lab] = node
    names, members = {}, {}
    for w in WIRES:
        root = find(w.a)
        names.setdefault(root, set()).add(w.net)
        members.setdefault(root, set()).update((w.a, w.b))
    for p in PARTS.values():
        if p.kind == "bus":
            for pid, _ in p.pins:
                node = f"{p.ref}.{pid}"
                if node in parent:
                    members[find(node)].add(node)
    out = {}
    for root, ns in names.items():
        assert len(ns) == 1, f"one net carries several names: {ns} {sorted(members[root])}"
        name = next(iter(ns))
        assert name not in out, f"net name {name} used for two separate nets"
        out[name] = sorted(members[root])
    return out


def unconnected():
    used = set()
    for w in WIRES:
        used.update((w.a, w.b))
    out = []
    for p in PARTS.values():
        for pid, _ in p.pins:
            if f"{p.ref}.{pid}" not in used and p.kind != "bus":
                out.append(f"{p.ref}.{pid}")
    return out


if __name__ == "__main__":
    n = nets()
    for k in sorted(n):
        print(f"{k:14s} {' '.join(n[k])}")
    print("unconnected:", unconnected())
    print(len(PARTS), "parts,", len(WIRES), "wires,", len(n), "nets")
