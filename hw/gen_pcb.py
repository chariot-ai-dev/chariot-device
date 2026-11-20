#!/usr/bin/python3
"""Developer-board PCB of the cape -> kicad/cape-dev/wc-cape-dev.kicad_pcb, out/pcb/*, docs/cape-dev-board.md

Same parts and nets as the cape in hw/design.py (pad nets are set, so KiCad shows the ratsnest;
the board is NOT routed). Purpose: show what is populated, grouped by function, with the reason
on the silkscreen; build it on a proto board or route it later.

Geometry: the P8 / P9 headers, the four mounting holes and the Ethernet slot are at the
BeagleBone cape positions (docs.beagleboard.org, BeagleBone Black SRM, figure 'Cape Board
Dimensions', inches, origin lower left: holes (0.575, 0.125) (0.575, 2.025) (3.175, 0.250)
(3.175, 1.900); pin 1 of P8 and of P9 at x = 0.800, odd pins in the lower row, P8 upper).
The board is larger than a cape (150 x 95 mm): standard through-hole parts need the room.
The extension carries the 24 V side and the cable ports.

Needs KiCad's Python module: run with /usr/bin/python3 (KiCad 9 PPA), not the .venv.
"""
import pathlib
import subprocess
import sys

import pcbnew

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import design as d                                          # noqa: E402
from pins import PINS                                       # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parent.parent
PCBDIR = ROOT / "kicad" / "cape-dev"
OUT = ROOT / "out" / "pcb"
FPLIB = pathlib.Path("/usr/share/kicad/footprints")
OX, OY = 40.0, 50.0                                         # board origin on the drawing sheet
BW, BH = 150.0, 95.0

# cape coordinates (inch, origin lower left) -> board mm
CAPE_X0, CAPE_TOP = 5.08, 12.0
def cape(xi, yi):
    return CAPE_X0 + xi * 25.4, CAPE_TOP + (2.15 - yi) * 25.4

P8_PIN1 = cape(0.800, 1.975)
P9_PIN1 = cape(0.800, 0.075)
HOLES = [cape(0.575, 2.025), cape(0.575, 0.125), cape(3.175, 1.900), cape(3.175, 0.250)]
NOTCH = (0.0, cape(0, 1.525)[1], 24.0, cape(0, 0.650)[1])   # x0, y0, x1, y1: room for the AI-64 Ethernet jack

FP = {  # kind -> (library, footprint)
    "r": ("Resistor_THT", "R_Axial_DIN0207_L6.3mm_D2.5mm_P7.62mm_Horizontal"),
    "rnet": ("Resistor_THT", "R_Array_SIP9"),
    "c": ("Capacitor_THT", "C_Disc_D5.0mm_W2.5mm_P5.00mm"),
    "cfilm": ("Capacitor_THT", "C_Rect_L7.2mm_W2.5mm_P5.00mm_FKS2_FKP2_MKS2_MKP2"),
    "cpol": ("Capacitor_THT", "CP_Radial_D10.0mm_P5.00mm"),
    "d35": ("Diode_THT", "D_DO-35_SOD27_P7.62mm_Horizontal"),
    "d41": ("Diode_THT", "D_DO-41_SOD81_P10.16mm_Horizontal"),
    "dip20": ("Package_DIP", "DIP-20_W7.62mm_Socket"),
    "dip16": ("Package_DIP", "DIP-16_W7.62mm_Socket"),
    "dip4": ("Package_DIP", "DIP-4_W7.62mm"),
    "to220": ("Package_TO_SOT_THT", "TO-220-3_Vertical"),
    "to92": ("Package_TO_SOT_THT", "TO-92_Inline"),
    "hdr2x23": ("Connector_PinHeader_2.54mm", "PinHeader_2x23_P2.54mm_Vertical"),
    "hole": ("MountingHole", "MountingHole_3.2mm_M3"),
    "term6": ("TerminalBlock_Phoenix", "TerminalBlock_Phoenix_MKDS-1,5-6-5.08_1x06_P5.08mm_Horizontal"),
}
def hdr(n, sock=False):
    lib = "Connector_PinSocket_2.54mm" if sock else "Connector_PinHeader_2.54mm"
    return (lib, f"{'PinSocket' if sock else 'PinHeader'}_1x{n:02d}_P2.54mm_Vertical")
def xh(n):
    return ("Connector_JST", f"JST_XH_B{n}B-XH-A_1x{n:02d}_P2.50mm_Vertical")

# design pin name -> footprint pad number
PADMAP = {"diode": {"K": "1", "A": "2"}, "pmos": {"G": "1", "D": "2", "S": "3"},
          "npn": {"E": "1", "B": "2", "C": "3"}, "cpol": {"+": "1", "-": "2"}}

# ---------------------------------------------------------------------------------------------
# placement: ref -> (footprint, pin-1 x, pin-1 y, rotation)   (board mm, y down)
PL = {}
def at(ref, fp, x, y, rot=0):
    PL[ref] = (fp, x, y, rot)

# headers and holes
at("P8", FP["hdr2x23"], *P8_PIN1, 90)
at("P9", FP["hdr2x23"], *P9_PIN1, 90)
for i, (x, y) in enumerate(HOLES, 1):
    at(f"H{i}", FP["hole"], x, y)

# A: motor gate (level shifter + dead-man), between the headers, top half
U1X, U1Y = 30.48, 31.5
at("U1", FP["dip20"], U1X, U1Y, 90)                        # pins 1-10 lower row ->, 20..11 upper row
at("RN1", FP["rnet"], U1X, U1Y + 3.6)                      # RN1 pin k under U1 pin k (inputs)
at("RN2", FP["rnet"], U1X + 2.54, U1Y - 7.62 - 3.6)        # RN2 pin k over U1 pin 20-k (outputs)
at("C3", FP["c"], 56.6, U1Y - 0.4, 90)
U3X = 60.96
at("U3", FP["dip16"], U3X, U1Y, 90)
at("R2", FP["r"], 59.6, 20.3)
at("C6", FP["cfilm"], 70.2, 20.3)
at("R1", FP["r"], 60.2, U1Y + 3.6)
at("R3", FP["r"], 70.6, U1Y + 3.6)
at("C7", FP["c"], 82.2, U1Y - 0.4, 90)

# B: current sense, four identical rows
SENSE_ROWS = [("IS_L_FWD", "10", "P9_39"), ("IS_L_REV", "11", "P9_40"),
              ("IS_R_FWD", "12", "P9_33"), ("IS_R_REV", "13", "P9_36")]
for i, (sig, n, pin) in enumerate(SENSE_ROWS):
    y = 44.0 + i * 4.0
    at(f"R{n}A", FP["r"], 27.4, y)
    at(f"R{n}B", FP["r"], 37.6, y)
    at(f"C{n}", FP["c"], 47.8, y)
    at(f"D{n}a", FP["d35"], 63.5, y, 180)                  # K (pad 1) right, A left
    at(f"D{n}b", FP["d35"], 73.7, y, 180)

# sensors: IMU sockets left of the headers
at("J8", hdr(8, True), 3.5, 22.6, 90)
at("J9", hdr(7, True), 3.5, 56.4, 90)
at("J13", hdr(1), 22.6, 56.4)

# ports along the bottom edge, series resistors above them
PY = 90.6
for ref, fp, x in (("J10", hdr(4), 3.6), ("J6", xh(4), 16.2), ("J7", xh(4), 29.8),
                   ("J14", xh(6), 43.4), ("J11", xh(8), 61.9), ("J12", xh(8), 85.4)):
    at(ref, fp, x, PY, 90 if ref == "J10" else 0)
for ref, x, y in (("R30", 16.0, 79.4), ("R31", 16.0, 83.4), ("R32", 29.6, 79.4), ("R33", 29.6, 83.4),
                  ("R51", 43.2, 79.4), ("R52", 43.2, 83.4), ("R40", 59.6, 79.4), ("R41", 69.6, 79.4),
                  ("R42", 59.6, 83.4), ("R43", 81.6, 79.4), ("R44", 91.6, 79.4), ("R45", 81.6, 83.4)):
    at(ref, FP["r"], x, y)
at("R53", FP["r"], 54.6, 84.6, 90)

# driver links (5 V logic) along the top of the extension
at("J2", hdr(8), 96.0, 4.0, 90)
at("J3", hdr(8), 122.0, 4.0, 90)
at("R8", FP["r"], 104.4, 9.6)
at("R9", FP["r"], 130.4, 9.6)
at("C5", FP["cpol"], 96.2, 15.6)

# 24 V side: brakes, e-stop sense, voltage dividers, J4
ZONE_X = 114.0
for side, dy, q, qn, r, rgs, rg, dd in (("L", 0.0, "Q1", "Q4", "R4", "R24", "R26", "D3"),
                                         ("R", 21.0, "Q2", "Q5", "R5", "R25", "R27", "D4")):
    at(dd, FP["d41"], 117.0, 27.5 + dy)
    at(qn, FP["to92"], 106.0, 34.0 + dy)
    at(q, FP["to220"], 119.0, 34.0 + dy)
    at(r, FP["r"], 100.4, 39.4 + dy)
    at(rg, FP["r"], 115.6, 39.4 + dy)
    at(rgs, FP["r"], 115.6, 43.6 + dy)
at("U2", FP["dip4"], 119.0, 74.6, 180)                     # LED pins right (24 V), transistor left
at("R6", FP["r"], 121.6, 69.0)
at("D5", FP["d35"], 129.6, 78.4, 180)
at("R7", FP["r"], 106.0, 79.0, 90)
at("C4", FP["c"], 102.5, 79.0, 90)
at("R20", FP["r"], 116.0, 86.0)
at("R21", FP["r"], 126.2, 86.0)
at("C20", FP["c"], 136.4, 86.0)
at("R22", FP["r"], 116.0, 90.4)
at("R23", FP["r"], 126.2, 90.4)
at("C21", FP["c"], 136.4, 90.4)
at("J4", FP["term6"], 142.4, 29.0, 270)

# ---------------------------------------------------------------------------------------------
# silkscreen: block frames, titles and the reason for each block
BLOCKS = [  # x0, y0, x1, y1, title, lines
    (25.2, 18.6, 84.0, 37.4, "", []),
    (25.2, 39.2, 84.0, 59.6, "CURRENT SENSE x4  BTS7960 IS -> ADC (1.8 V max)", []),
    (1.4, 18.4, 23.6, 27.0, "IMU 1  GY-521 (I2C2)", []),
    (1.4, 51.4, 24.6, 60.2, "IMU 2  LSM6DS3 (SPI6 CS0)", []),
    (1.4, 73.4, 108.0, 94.4, "PORTS  3.3 V UARTs, I2C, camera IMU SPI", []),
    (92.6, 1.2, 148.8, 21.4, "DRIVER LINKS  5 V + PWM  NOT ETHERNET", []),
    (ZONE_X, 21.6, 148.8, 94.4, "24 V SIDE", []),
]
NOTES = [  # x, y, size, text (left aligned), optional angle
    (86.4, 36.6, 0.9, "MOTOR GATE  3.3 V -> 5 V", 90),
    (26.0, 38.6, 0.65, "U1 buffers 8 lines (PWM, EN, BRAKE) to 5 V.  U3 dead-man: U1 drives only while DRV_ARM toggles; stop -> off in 10 ms.", 0),
    (26.0, 60.4, 0.65, "RN1 / RN2: AI-64 off, booting or a pin floating -> every output low = motors off, brakes applied.", 0),
    (26.4, 41.5, 0.6, "per row: 820R + 220R = IS burden and /4.7 divider,  2.2 uF filter,  2 x 1N4148 clamp (1.4 V)", 0),
    (105.0, 14.4, 0.65, "J2 / J3 -> Cat5e -> RJ45-TERM -> IBT-2 header", 0),
    (105.0, 15.6, 0.65, "R8 / R9 10R fusible: limit a ground-loop current", 0),
    (105.0, 16.8, 0.65, "C5: 5 V reservoir for the driver logic", 0),
    (114.8, 23.9, 0.6, "BRAKE: Q4 NPN level shift -> Q1 P-FET high side", 0),
    (114.8, 24.9, 0.6, "(VGS = VBRK / 2), D3 flyback. BRAKE high = released", 0),
    (114.8, 81.3, 0.6, "E-STOP: PC817 isolates VBRK. VBRK gone ->", 0),
    (114.8, 82.3, 0.6, "sense high -> arming refused", 0),
    (114.8, 83.4, 0.6, "VBAT / VMOT: 180k / 10k = /19, 29.2 V -> 1.54 V", 0),
    (2.0, 2.4, 1.1, "WC CAPE  developer layout", 0),
    (2.0, 4.2, 0.8, "generated from hw/design.py, rev A", 0),
    (2.0, 5.6, 0.8, "not routed: nets set, see ratsnest", 0),
    (2.0, 7.0, 0.8, "dashed line: BeagleBone cape outline", 0),
    (2.0, 8.4, 0.8, "slot at left: AI-64 Ethernet jack", 0),
]
ROW_LABEL = {  # ref of the row's first part -> label at the row's right end
    "R10A": "IS L FWD -> P9_39", "R11A": "IS L REV -> P9_40",
    "R12A": "IS R FWD -> P9_33", "R13A": "IS R REV -> P9_36",
    "R20": "VBAT -> P9_35", "R22": "VMOT -> P9_37",
}
PORT_LABEL = {"J10": "COMPASS", "J6": "GPS", "J7": "ELRS", "J14": "JOYSTICK", "J11": "CAM IMU L",
              "J12": "CAM IMU R"}


def V(x, y):
    return pcbnew.VECTOR2I(pcbnew.FromMM(OX + x), pcbnew.FromMM(OY + y))


def text(board, s, x, y, size, layer=pcbnew.F_SilkS, angle=0, left=True, bold=False):
    t = pcbnew.PCB_TEXT(board)
    t.SetText(s)
    t.SetPosition(V(x, y))
    t.SetLayer(layer)
    t.SetTextSize(pcbnew.VECTOR2I(pcbnew.FromMM(size), pcbnew.FromMM(size)))
    t.SetTextThickness(pcbnew.FromMM(size * (0.2 if bold else 0.13)))
    t.SetTextAngle(pcbnew.EDA_ANGLE(angle, pcbnew.DEGREES_T))
    if left:
        t.SetHorizJustify(pcbnew.GR_TEXT_H_ALIGN_LEFT)
    board.Add(t)


def seg(board, a, b, layer, w=0.12):
    s = pcbnew.PCB_SHAPE(board)
    s.SetShape(pcbnew.SHAPE_T_SEGMENT)
    s.SetStart(V(*a))
    s.SetEnd(V(*b))
    s.SetLayer(layer)
    s.SetWidth(pcbnew.FromMM(w))
    board.Add(s)


def rect(board, x0, y0, x1, y1, layer, w=0.12):
    for a, b in (((x0, y0), (x1, y0)), ((x1, y0), (x1, y1)), ((x1, y1), (x0, y1)), ((x0, y1), (x0, y0))):
        seg(board, a, b, layer, w)


def dashed(board, pts, layer, w=0.1, on=1.2, off=0.8):
    import math
    for (ax, ay), (bx, by) in zip(pts, pts[1:]):
        L = math.hypot(bx - ax, by - ay)
        t = 0.0
        while t < L:
            t1 = min(t + on, L)
            seg(board, (ax + (bx - ax) * t / L, ay + (by - ay) * t / L),
                (ax + (bx - ax) * t1 / L, ay + (by - ay) * t1 / L), layer, w)
            t = t1 + off


def rounded(x0, y0, x1, y1, rl, rr, n=8):
    """closed outline with corner radius rl on the left corners, rr on the right ones"""
    import math
    pts = []
    for cx, cy, r, a0 in ((x1 - rr, y0 + rr, rr, -90), (x1 - rr, y1 - rr, rr, 0),
                          (x0 + rl, y1 - rl, rl, 90), (x0 + rl, y0 + rl, rl, 180)):
        for k in range(n + 1):
            a = math.radians(a0 + 90 * k / n)
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts + [pts[0]]


def place_ref(fp, lib, name):
    """silkscreen reference where it can be read next to its part (below a horizontal 2-pin
    part, right of a vertical one, right of TO-220s and resistor networks)"""
    pads = sorted(fp.Pads(), key=lambda p: (len(p.GetNumber()), p.GetNumber()))
    if not pads or not pads[0].GetNumber():
        return
    r = fp.Reference()
    r.SetTextSize(pcbnew.VECTOR2I(pcbnew.FromMM(0.8), pcbnew.FromMM(0.8)))
    r.SetTextThickness(pcbnew.FromMM(0.12))
    a, b = pads[0].GetPosition(), pads[-1].GetPosition()
    mm = pcbnew.FromMM
    if lib in ("Resistor_THT", "Capacitor_THT", "Diode_THT") and len(pads) == 2 and "CP_" not in name:
        if abs(a.y - b.y) < mm(0.1):
            r.SetPosition(pcbnew.VECTOR2I((a.x + b.x) // 2, a.y + mm(2.0)))
            r.SetTextAngle(pcbnew.EDA_ANGLE(0, pcbnew.DEGREES_T))
        else:
            r.SetPosition(pcbnew.VECTOR2I(a.x + mm(2.0), (a.y + b.y) // 2))
            r.SetTextAngle(pcbnew.EDA_ANGLE(90, pcbnew.DEGREES_T))
    elif "SIP" in name:
        r.SetPosition(pcbnew.VECTOR2I(max(a.x, b.x) + mm(3.0), a.y))
        r.SetTextAngle(pcbnew.EDA_ANGLE(0, pcbnew.DEGREES_T))
    elif "TO-220" in name:
        r.SetPosition(pcbnew.VECTOR2I(max(a.x, b.x) + mm(4.2), a.y - mm(1.0)))
        r.SetTextAngle(pcbnew.EDA_ANGLE(0, pcbnew.DEGREES_T))


def pad_of(ref, pid):
    """design 'REF.pin' -> (footprint ref, pad number) or None (part not on this board)"""
    p = d.PARTS.get(ref)
    if ref == "AI64":
        h, n = pid.split("_")
        return h, n
    if p is None or ref not in PL:
        if ref in ("D10", "D11", "D12", "D13"):              # 2 x 1N4148 in series: split
            return (f"{ref}a", "2") if pid == "A" else (f"{ref}b", "1")
        return None
    kind = p.kind
    if kind in ("diode", "diode2"):
        return ref, PADMAP["diode"][pid]
    if kind in PADMAP:
        return ref, PADMAP[kind][pid]
    return ref, pid


def kind_fp_value(ref):
    p = d.PARTS.get(ref)
    if p is None:
        base = ref[:-1]
        return "1N4148", f"{d.PARTS[base].name} ({'upper' if ref.endswith('a') else 'lower'} diode)"
    return p.value or p.name.split(",")[0], p.name


def build():
    cape_parts = {r for r, p in d.PARTS.items() if p.where == "cape" and r not in ("BB", "IMU1", "IMU2")}
    placed = {r for r in PL if not r.startswith(("P8", "P9", "H")) and not r[-1] in "ab"}
    placed |= {r[:-1] for r in PL if r[-1] in "ab" and r[:-1] in d.PARTS}
    missing, extra = cape_parts - placed, placed - cape_parts
    assert not missing and not extra, (missing, extra)

    board = pcbnew.CreateEmptyBoard()
    ds = board.GetDesignSettings()
    ds.SetBoardThickness(pcbnew.FromMM(1.6))

    # nets
    netobj = {}
    def net(name):
        if name not in netobj:
            n = pcbnew.NETINFO_ITEM(board, name)
            board.Add(n)
            netobj[name] = n
        return netobj[name]
    padnet = {}
    for name, members in d.nets().items():
        for m in members:
            ref, pid = m.split(".", 1)
            loc = pad_of(ref, pid)
            if loc:
                padnet[loc] = name
    for n in ("10", "11", "12", "13"):
        padnet[(f"D{n}a", "1")] = padnet[(f"D{n}b", "2")] = f"D{n}_MID"

    # footprints
    fps = {}
    for ref, ((lib, name), x, y, rot) in PL.items():
        fp = pcbnew.FootprintLoad(str(FPLIB / f"{lib}.pretty"), name)
        assert fp is not None, name
        fp.SetFPID(pcbnew.LIB_ID(lib, name))
        fp.SetReference(ref)
        if ref in ("P8", "P9"):
            fp.SetValue(f"{ref} 2x23 stacking header")
        elif ref.startswith("H"):
            fp.SetValue("M3")
            fp.Reference().SetVisible(False)
        else:
            fp.SetValue(kind_fp_value(ref)[0])
        fp.SetOrientationDegrees(rot)
        fp.SetPosition(V(0, 0))
        p1 = [p for p in fp.Pads() if p.GetNumber() in ("1", "")][0].GetPosition()
        org = V(x, y)
        fp.SetPosition(pcbnew.VECTOR2I(org.x - p1.x + V(0, 0).x, org.y - p1.y + V(0, 0).y))
        for pad in fp.Pads():
            nm = padnet.get((ref, pad.GetNumber()))
            if nm:
                pad.SetNet(net(nm))
        fp.Value().SetVisible(False)
        place_ref(fp, lib, name)
        board.Add(fp)
        fps[ref] = fp

    # outline (with the Ethernet slot) and the cape outline for reference
    x0, ny0, x1, ny1 = NOTCH
    edge = [(0, 0), (BW, 0), (BW, BH), (0, BH), (0, ny1), (x1, ny1), (x1, ny0), (0, ny0), (0, 0)]
    for a, b in zip(edge, edge[1:]):
        seg(board, a, b, pcbnew.Edge_Cuts, 0.1)
    cx0, cy0 = cape(0, 2.15)
    cx1, cy1 = cape(3.4, 0)
    dashed(board, rounded(cx0, cy0, cx1, cy1, 6.35, 12.7), pcbnew.F_SilkS, 0.12)

    # header signal labels (only the pins this board uses)
    used = {f"{p.hdr}_{p.num}": p.signal for p in PINS}
    used.update({"P9_1": "GND", "P9_2": "GND", "P8_1": "GND", "P8_2": "GND", "P9_3": "3V3",
                 "P9_4": "3V3", "P9_7": "5V", "P9_8": "5V", "P9_34": "AGND"})
    for h, (px, py), up in (("P8", P8_PIN1, True), ("P9", P9_PIN1, False)):
        text(board, h, px - 4.6, py - 1.27, 1.4, bold=True, left=False)
        for n in range(1, 47):
            sig = used.get(f"{h}_{n}")
            if not sig:
                continue
            col = (n - 1) // 2
            x = px + col * 2.54 + (-0.55 if n % 2 else 0.55)
            if up:   # labels above P8, reading bottom-to-top
                y = py - 2.54 - 2.1
                text(board, f"{n} {sig}", x, y, 0.62, angle=90)
            else:    # labels below P9
                y = py + 3.2
                text(board, f"{n} {sig}", x, y, 0.62, angle=90, left=False)
                # right-justified at 90 deg: text ends at (x, y) and runs downwards... keep left
    # blocks and notes
    for bx0, by0, bx1, by1, title, _ in BLOCKS:
        rect(board, bx0, by0, bx1, by1, pcbnew.F_SilkS, 0.15)
        if title:
            text(board, title, bx0 + 0.6, by0 + 1.1, 0.9, bold=True)
    for x, y, size, s, ang in NOTES:
        text(board, s, x, y, size, angle=ang)
    for ref, label in ROW_LABEL.items():
        fp = fps[ref]
        y = pcbnew.ToMM(fp.GetPosition().y) - OY
        xend = {"R20": 142.2, "R22": 142.2}.get(ref, 76.2)
        text(board, label if ref not in ("R20", "R22") else label.replace(" -> ", "\n"), xend, y, 0.6)
    for ref, label in PORT_LABEL.items():
        fp = fps[ref]
        x = pcbnew.ToMM(fp.GetPosition().x) - OX
        text(board, label, x - 0.6, 76.4 if ref != "J10" else 86.0, 0.8, bold=True)
    # e-stop / brake zone boundary stays visible through the frame of the 24 V block
    PCBDIR.mkdir(parents=True, exist_ok=True)
    out = PCBDIR / "wc-cape-dev.kicad_pcb"
    pcbnew.SaveBoard(str(out), board)
    pro = PCBDIR / "wc-cape-dev.kicad_pro"
    if not pro.exists():
        pro.write_text((pathlib.Path("/usr/share/kicad/template/kicad.kicad_pro")).read_text())
    return out, fps, padnet


def courtyard_check(pcb):
    """DRC: everything except unrouted nets must be clean (overlaps, holes, edge clearance)."""
    rpt = OUT / "drc.json"
    subprocess.run(["kicad-cli", "pcb", "drc", "--format", "json", "--severity-error",
                    "-o", str(rpt), str(pcb)], check=True, capture_output=True)
    import json
    j = json.loads(rpt.read_text())
    def benign(v):   # the cape's own geometry: M3 hole 4.4 mm from the header end pins (clears a screw head)
        refs = {i["description"].split()[-1] for i in v["items"]}
        return v["type"] == "courtyards_overlap" and refs in ({"H3", "P8"}, {"H4", "P9"})
    bad = [v for v in j.get("violations", []) if v["type"] != "unconnected_items" and not benign(v)]
    kinds = {}
    for v in bad:
        kinds.setdefault(v["type"], []).append(" / ".join(i["description"] for i in v["items"]))
    return kinds, len(j.get("unconnected_items", []))


def export(pcb):
    OUT.mkdir(parents=True, exist_ok=True)
    base = str(OUT / "wc-cape-dev")
    run = lambda *a: subprocess.run(["kicad-cli", "pcb", *a], check=True, capture_output=True)
    run("export", "svg", "--mode-single", "--page-size-mode", "2", "--exclude-drawing-sheet",
        "--layers", "Edge.Cuts,F.Cu,F.Silkscreen", "-o", base + "-top.svg", str(pcb))
    run("export", "pdf", "--mode-single", "--layers", "Edge.Cuts,F.Fab,F.Silkscreen", "--black-and-white",
        "-o", base + "-assembly.pdf", str(pcb))
    run("render", "--side", "top", "--width", "3000", "--height", "1900", "--quality", "high",
        "--background", "opaque", "--zoom", "1.05", "-o", base + "-3d-top.png", str(pcb))
    run("render", "--side", "top", "--width", "3000", "--height", "1900", "--quality", "high",
        "--background", "opaque", "--rotate", "-35,0,-12", "--perspective", "--zoom", "0.95",
        "-o", base + "-3d-angle.png", str(pcb))


def docs(fps, padnet):
    by_ref = {}
    for (ref, pad), n in padnet.items():
        by_ref.setdefault(ref, {})[pad] = n
    groups = [
        ("Motor gate (level shifter + dead-man)", ["U1", "RN1", "RN2", "C3", "U3", "R1", "R2", "R3", "C6", "C7", "C5"]),
        ("Driver links", ["J2", "J3", "R8", "R9"]),
        ("Current sense", [f"{p}{n}{s}" for n in ("10", "11", "12", "13") for p, s in (("R", "A"), ("R", "B"), ("C", ""), ("D", "a"), ("D", "b"))]),
        ("Brakes (24 V side)", ["Q4", "R4", "R26", "R24", "Q1", "D3", "Q5", "R5", "R27", "R25", "Q2", "D4"]),
        ("E-stop sense", ["U2", "R6", "D5", "R7", "C4"]),
        ("Battery / motor bus voltage", ["R20", "R21", "C20", "R22", "R23", "C21"]),
        ("24 V terminal", ["J4"]),
        ("IMU sockets", ["J8", "J9", "J13"]),
        ("Ports", ["J10", "J6", "R30", "R31", "J7", "R32", "R33", "J14", "R51", "R52", "R53",
                   "J11", "R40", "R41", "R42", "J12", "R43", "R44", "R45"]),
    ]
    md = ["<!-- GENERATED by hw/gen_pcb.py: do not edit -->", "# Cape developer board: what is populated and why\n",
          "Board: 150 x 95 mm. The P8 / P9 headers, the four M3 holes and the Ethernet slot sit at the "
          "BeagleBone cape positions; the dashed outline on the silkscreen is the cape size "
          "(86.4 x 54.6 mm). The extension (right and bottom) carries the 24 V side and the cable "
          "ports. Nets come from `hw/design.py`; the board is not routed.\n",
          "Pictures: `out/pcb/wc-cape-dev-3d-top.png`, `-3d-angle.png`, `-top.svg`, `-assembly.pdf` "
          "(F.Fab: every part's outline and reference). KiCad: `kicad/cape-dev/wc-cape-dev.kicad_pcb`.\n"]
    seen = set()
    for title, refs in groups:
        md += [f"## {title}\n", "| Ref | Value | Why (role) | Pads -> nets |", "|---|---|---|---|"]
        for r in refs:
            seen.add(r)
            val, role = kind_fp_value(r)
            pads = ", ".join(f"{k}={v}" for k, v in sorted(by_ref.get(r, {}).items(), key=lambda kv: (len(kv[0]), kv[0])))
            md.append(f"| {r} | {val} | {role} | {pads} |")
        md.append("")
    rest = sorted(set(fps) - seen - {"P8", "P9", "H1", "H2", "H3", "H4"})
    assert not rest, rest
    md += ["## Header pins used\n", "| Pin | Signal | Owner | Note |", "|---|---|---|---|"]
    for p in sorted(PINS, key=lambda p: (p.hdr, p.num)):
        md.append(f"| {p.header} | {p.signal} | {p.owner.split(' ')[0]} | {p.note} |")
    (ROOT / "docs" / "cape-dev-board.md").write_text("\n".join(md) + "\n")


def main():
    pcb, fps, padnet = build()
    OUT.mkdir(parents=True, exist_ok=True)
    kinds, unrouted = courtyard_check(pcb)
    for k, items in sorted(kinds.items()):
        print(f"DRC {k}: {len(items)}")
        for it in items[:12]:
            print("   ", it)
    docs(fps, padnet)
    export(pcb)
    print(f"pcb: {len(fps)} footprints, {len(set(padnet.values()))} nets, {unrouted} unrouted connections, "
          f"{sum(len(v) for v in kinds.values())} DRC errors besides unrouted")
    if kinds and "--allow-drc" not in sys.argv:
        sys.exit(1)


if __name__ == "__main__":
    main()
