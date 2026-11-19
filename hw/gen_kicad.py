#!/usr/bin/env python3
"""design.py -> kicad/wc-prototype.kicad_pro + root and sub-sheet .kicad_sch + wc.kicad_sym

Style: every part is placed once, on the sheet of its function; every pin gets a
short stub and a global label with its net name, so no wire ever crosses a
symbol or another wire.  Nets are exactly design.nets().
Checks afterwards (hw/check_kicad.py): kicad-cli ERC and KiCad's own netlist
compared pin by pin with design.nets().
"""
import json
import pathlib
import uuid

import design as d
from pins import BY_HEADER

ROOT = pathlib.Path(__file__).resolve().parent.parent
KDIR = ROOT / "kicad"
PROJECT = "wc-prototype"
NS = uuid.UUID("6f0a8c0e-5d1b-4c57-9a55-77c1d3a4e001")
G = 2.54


def uid(*key):
    return str(uuid.uuid5(NS, "/".join(map(str, key))))


def q(s):
    return '"' + str(s).replace("\\", "\\\\").replace('"', "'") + '"'


def f(x):
    return f"{round(x, 4):g}"


FONT = "(effects (font (size 1.27 1.27)))"

# ---------------------------------------------------------------------------
# sheets: name -> (title, [part refs in placement order], columns)
SHEETS = [
    ("controller", "AI-64 headers P8 / P9: every pin used by this design",
     ["AI64", "JDC", "ETH"]),
    ("power", "Battery, fuses, e-stop contactor, always-on converters",
     ["BT1", "F1", "S0", "XP", "XN", "F2", "F3", "F6", "S1", "K1", "D1", "XM", "PS1", "PS2", "X12"]),
    ("motor-power", "Motor bus, BTS7960 drivers, motors, brake supply",
     ["M1", "M2", "C1", "C2", "D2", "F4", "F7", "MOT_L", "MOT_R", "RJ1", "RJ2", "RJ3", "RJ4"]),
    ("motor-drive", "Logic board: level shifter U1, dead-man U3, driver connectors",
     ["U1", "RN1", "RN2", "U3", "R1", "R2", "C6", "C7", "R3", "C3", "C5", "J2", "R8", "J3", "R9"]),
    ("brakes-estop", "Logic board: brake drivers and e-stop sense",
     ["J4", "Q1", "Q4", "R4", "R24", "R26", "D3", "Q2", "Q5", "R5", "R25", "R27", "D4", "U2", "R6", "D5", "R7", "C4"]),
    ("sense", "Logic board: current sense and battery voltage to the ADC pins",
     ["R10A", "R10B", "C10", "D10", "R11A", "R11B", "C11", "D11", "R12A", "R12B", "C12",
      "D12", "R13A", "R13B", "C13", "D13", "R20", "R21", "C20", "R22", "R23", "C21"]),
    ("sensors-radio", "Logic board connectors: IMUs, compass, GPS, ExpressLRS",
     ["J8", "IMU1", "J9", "J13", "IMU2", "J10", "MAG1", "J6", "R30", "R31", "GPS1", "J7", "R32",
      "R33", "RX1"]),
    ("camera-imu", "Front camera IMUs on SPI6: J11 / J12, harness, carriers",
     ["R40", "R41", "R42", "J11", "R43", "R44", "R45", "J12", "CJ1", "R46", "R47", "C30", "C31",
      "IMU3", "CJ2", "R48", "R49", "C32", "C33", "IMU4"]),
    ("joystick", "Force joystick: cells, HX711, ESP32-C3, cable, cape J14",
     ["J14", "R51", "R52", "R53", "JS1", "U10", "SW10", "R50", "SW11", "LED10", "HX1", "HX2",
      "LC1", "RB1", "RB2", "LC2", "RB3", "RB4"]),
    ("vision", "Vision, network, USB: cameras, switch, fan, hub, phone",
     ["CAM1", "CAM2", "CAM3", "CAM4", "SW1", "FAN1", "USBA", "F8", "HUB1", "PHONE1"]),
]
TITLE = "Wheelchair prototype interconnect (BeagleBone AI-64)"
COMPANY = "wc-hardware: wheelchair prototype"
SOURCE = "hw/design.py"
NOTE2 = "Sources: hw/pins.py + hw/design.py. Off-board wiring: out/wiring/. Build list: docs/board-links.md."
SKIP = {"BB"}        # the supply rails are the nets +5V / +3V3 / GND themselves

TWO_PIN = {"r", "c", "cpol", "diode", "diode2", "tvs", "fuse"}
LABEL_W = 24.0      # room for a global label left / right of a symbol


def kref(ref):
    """KiCad wants <letters><number>."""
    return ref


class Sym:
    """Library symbol for one part: box + pins left/right."""

    def __init__(self, part):
        self.p = part
        pins = part.pins
        self.two = part.kind in TWO_PIN and len(pins) == 2
        if self.two:
            self.left, self.right = [pins[0]], [pins[1]]
            self.w, self.h = 7.62, 2.54
        elif part.kind in ("ahct541", "hct123"):
            half = len(pins) // 2
            self.left, self.right = pins[:half], pins[half:][::-1]
        elif part.kind == "ai64":
            p8 = sorted([x for x in pins if x[0].startswith("P8")], key=lambda x: int(x[0][3:]))
            p9 = sorted([x for x in pins if x[0].startswith("P9")], key=lambda x: int(x[0][3:]))
            self.left, self.right = p8, p9
        elif part.kind == "bus" or len(pins) <= 2 or part.kind in ("conn", "rnet", "rails", "camera"):
            self.left, self.right = [], list(pins)
            if part.kind in ("conn",):
                self.left, self.right = list(pins), []
        else:
            half = (len(pins) + 1) // 2
            self.left, self.right = pins[:half], pins[half:]
        if not self.two:
            rows = max(len(self.left), len(self.right), 1)
            longest = max(len(l) for _, l in pins)
            both = bool(self.left) and bool(self.right)
            self.w = G * max(5, round((longest * (2 if both else 1) * 1.0 + (6 if both else 3)) / G))
            self.h = G * (rows + 1)
        self.name = part.ref
        self.plen = G if max(len(str(i)) for i, _ in pins) <= 2 else 3 * G
        if self.two:
            self.plen = G

    def pin_xy(self, pid):
        """Connection point relative to the symbol origin (schematic axes, y down)."""
        for side, lst in (("L", self.left), ("R", self.right)):
            for i, (p, _) in enumerate(lst):
                if p == pid:
                    if self.two:
                        y = 0
                    else:
                        y = -self.h / 2 + G * (i + 1)
                    x = -(self.w / 2 + self.plen) if side == "L" else (self.w / 2 + self.plen)
                    return x, y, side
        raise KeyError(pid)

    def lib(self):
        p = self.p
        hide = "(pin_numbers (hide yes)) (pin_names (offset 0.508) (hide yes))" if self.two \
            else "(pin_names (offset 0.762))"
        out = [f'  (symbol {q(self.name)} {hide} (exclude_from_sim no) (in_bom yes) (on_board yes)',
               f'    (property "Reference" {q(prefix(p.ref))} (at 0 {f(self.h/2+3.81)} 0) {FONT})',
               f'    (property "Value" {q(self.name)} (at 0 {f(self.h/2+1.6)} 0) {FONT})',
               f'    (property "Footprint" "" (at 0 0 0) (effects (font (size 1.27 1.27)) (hide yes)))',
               f'    (property "Datasheet" "" (at 0 0 0) (effects (font (size 1.27 1.27)) (hide yes)))',
               f'    (property "Description" {q(p.desc or p.name)} (at 0 0 0) (effects (font (size 1.27 1.27)) (hide yes)))',
               f'    (symbol {q(self.name + "_0_1")}',
               f'      (rectangle (start {f(-self.w/2)} {f(self.h/2)}) (end {f(self.w/2)} {f(-self.h/2)})'
               f' (stroke (width 0.254) (type default)) (fill (type background))))',
               f'    (symbol {q(self.name + "_1_1")}']
        for pid, lab in p.pins:
            x, y, side = self.pin_xy(pid)
            ang = 0 if side == "L" else 180
            out.append(f'      (pin passive line (at {f(x)} {f(-y)} {ang}) (length {f(self.plen)})'
                       f' (name {q(lab)} {FONT}) (number {q(pid)} {FONT}))')
        out += ['    )', '    (embedded_fonts no)', '  )']
        return "\n".join(out)


def prefix(ref):
    return "".join(c for c in ref if not c.isdigit()) or "X"


# ---------------------------------------------------------------------------
def pin_nets():
    m = {}
    for net, members in d.nets().items():
        for x in members:
            m[x] = net
    return m


def value_text(p):
    if p.kind == "ai64":
        return "BeagleBone AI-64"
    if p.kind in TWO_PIN:
        return short(f"{p.value}: {p.name}", 60)
    return p.value or short(p.name, 64)


def short(name, n=34):
    return name if len(name) <= n else name[: n - 1].rstrip() + "…"


def place(parts, syms):
    """Shelf layout on A4 landscape; returns {ref: (x, y)} of symbol centres."""
    x0, y0, ymax, xmax = 22.0, 30.0, 180.0, 287.0
    pos, col_x, y, col_w = {}, x0, y0, 0.0
    for ref in parts:
        s = syms[ref]
        lw = LABEL_W if s.left else 4.0
        rw = LABEL_W if s.right else 4.0
        tw = len(value_text(d.PARTS[ref])) * 1.02 + 2      # the value text is centred on the symbol
        lw = max(lw, tw / 2 - s.w / 2 - s.plen)
        rw = max(rw, tw / 2 - s.w / 2 - s.plen)
        w = lw + s.w + 2 * s.plen + rw
        h = s.h + 11.0
        if y + h > ymax and y > y0:
            col_x += col_w + 4.0
            y, col_w = y0, 0.0
        cx = col_x + lw + s.plen + s.w / 2
        cy = y + 7.0 + s.h / 2
        pos[ref] = (snap(cx), snap(cy))
        y += h
        col_w = max(col_w, w)
    assert col_x + col_w <= xmax + 1, f"sheet too full: {parts[:3]}... needs {col_x + col_w:.0f} mm"
    return pos


def snap(v):
    return round(v / 1.27) * 1.27


def sheet_text(name, title, parts, syms, nets_of, root_uuid, page):
    sheet_uuid = uid("sheet", name)
    path = f"/{root_uuid}/{sheet_uuid}"
    out = [f'(kicad_sch (version 20250114) (generator "wc_gen_kicad") (generator_version "9.0")',
           f'  (uuid {q(uid("file", name))}) (paper "A4")',
           f'  (title_block (title {q(title)}) (date "2026-11-19") (rev "A")'
           f' (company {q(COMPANY)}) (comment 1 {q("GENERATED by hw/gen_kicad.py from " + SOURCE)}))',
           '  (lib_symbols']
    for ref in parts:
        out.append(syms[ref].lib().replace(f'(symbol {q(ref)} ', f'(symbol {q("wc:" + ref)} ', 1))
    out.append('  )')
    pos = place(parts, syms)
    out.append(f'  (text {q(title)} (exclude_from_sim no) (at 14 20 0)'
               f' (effects (font (size 2.5 2.5) (bold yes)) (justify left bottom)) (uuid {q(uid("t", name))}))')
    for ref in parts:
        s, p = syms[ref], d.PARTS[ref]
        sx, sy = pos[ref]
        out.append(f'  (symbol (lib_id {q("wc:" + ref)}) (at {f(sx)} {f(sy)} 0) (unit 1)'
                   f' (exclude_from_sim no) (in_bom yes) (on_board yes) (dnp no) (uuid {q(uid("s", ref))})')
        out.append(f'    (property "Reference" {q(kref(ref))} (at {f(sx)} {f(sy - s.h/2 - 3.6)} 0) {FONT})')
        out.append(f'    (property "Value" {q(value_text(p))} (at {f(sx)} {f(sy - s.h/2 - 1.5)} 0) {FONT})')
        out.append(f'    (property "Footprint" "" (at {f(sx)} {f(sy)} 0) (effects (font (size 1.27 1.27)) (hide yes)))')
        out.append(f'    (property "Datasheet" "" (at {f(sx)} {f(sy)} 0) (effects (font (size 1.27 1.27)) (hide yes)))')
        out.append(f'    (property "Description" {q(p.desc or p.name)} (at {f(sx)} {f(sy)} 0) (effects (font (size 1.27 1.27)) (hide yes)))')
        for pid, _ in p.pins:
            out.append(f'    (pin {q(pid)} (uuid {q(uid("p", ref, pid))}))')
        out.append(f'    (instances (project {q(PROJECT)} (path {q(path)} (reference {q(kref(ref))}) (unit 1))))')
        out.append('  )')
        for pid, _ in p.pins:
            px, py, side = s.pin_xy(pid)
            x, y = sx + px, sy + py
            net = nets_of.get(f"{ref}.{pid}")
            if net is None:
                out.append(f'  (no_connect (at {f(x)} {f(y)}) (uuid {q(uid("nc", ref, pid))}))')
                continue
            x2 = x - G if side == "L" else x + G
            ang, just = (180, "right") if side == "L" else (0, "left")
            out.append(f'  (wire (pts (xy {f(x)} {f(y)}) (xy {f(x2)} {f(y)})) (stroke (width 0) (type default))'
                       f' (uuid {q(uid("w", ref, pid))}))')
            out.append(f'  (global_label {q(net)} (shape passive) (at {f(x2)} {f(y)} {ang})'
                       f' (effects (font (size 1.27 1.27)) (justify {just})) (uuid {q(uid("l", ref, pid))})'
                       f' (property "Intersheetrefs" "${{INTERSHEET_REFS}}" (at 0 0 0)'
                       f' (effects (font (size 1.27 1.27)) (hide yes))))')
    out.append(f'  (embedded_fonts no)')
    out.append(')')
    return "\n".join(out) + "\n", sheet_uuid


def main():
    KDIR.mkdir(exist_ok=True)
    nets_of = pin_nets()
    syms = {ref: Sym(p) for ref, p in d.PARTS.items() if ref not in SKIP}
    placed = [r for _, _, parts in SHEETS for r in parts]
    missing = set(syms) - set(placed)
    assert not missing, f"parts on no sheet: {missing}"
    assert len(placed) == len(set(placed)), "part on two sheets"
    root_uuid = uid("root")
    root = [f'(kicad_sch (version 20250114) (generator "wc_gen_kicad") (generator_version "9.0")',
            f'  (uuid {q(root_uuid)}) (paper "A4")',
            f'  (title_block (title {q(TITLE)}) (date "2026-11-19")'
            f' (rev "A") (company "wc-hardware") (comment 1 {q("GENERATED by hw/gen_kicad.py from " + SOURCE)}))',
            '  (lib_symbols)',
            f'  (text {q(TITLE + ": sheet index")} (exclude_from_sim no) (at 14 20 0)'
            f' (effects (font (size 2.5 2.5) (bold yes)) (justify left bottom)) (uuid {q(uid("t", "root"))}))',
            f'  (text "Nets are joined by global labels: the same label = the same net on every sheet."'
            f' (exclude_from_sim no) (at 14 172 0) (effects (font (size 1.6 1.6)) (justify left bottom)) (uuid {q(uid("t", "root2"))}))',
            f'  (text {q(NOTE2)}'
            f' (exclude_from_sim no) (at 14 178 0) (effects (font (size 1.6 1.6)) (justify left bottom)) (uuid {q(uid("t", "root3"))}))']
    for i, (name, title, parts) in enumerate(SHEETS):
        text, su = sheet_text(name, title, parts, syms, nets_of, root_uuid, i + 2)
        (KDIR / f"{name}.kicad_sch").write_text(text)
        x, y = 20 + (i % 2) * 135, 30 + (i // 2) * 23
        root.append(
            f'  (sheet (at {x} {y}) (size 120 15) (exclude_from_sim no) (in_bom yes) (on_board yes) (dnp no)'
            f' (stroke (width 0.1524) (type solid)) (fill (color 255 255 225 1.0)) (uuid {q(su)})\n'
            f'    (property "Sheetname" {q(f"{i+2}-{name}")} (at {x} {f(y - 0.8)} 0)'
            f' (effects (font (size 1.4 1.4)) (justify left bottom)))\n'
            f'    (property "Sheetfile" {q(name + ".kicad_sch")} (at {x} {f(y + 15.8)} 0)'
            f' (effects (font (size 1.27 1.27)) (justify left top)))\n'
            f'    (property "Description" {q(title)} (at {x + 3} {y + 8.5} 0)'
            f' (effects (font (size 1.5 1.5)) (justify left)))\n'
            f'    (instances (project {q(PROJECT)} (path {q("/" + root_uuid)} (page {q(i + 2)})))))')
    root.append('  (sheet_instances (path "/" (page "1")))')
    root.append('  (embedded_fonts no)')
    root.append(')')
    (KDIR / f"{PROJECT}.kicad_sch").write_text("\n".join(root) + "\n")
    lib = ['(kicad_symbol_lib (version 20241209) (generator "wc_gen_kicad") (generator_version "9.0")']
    lib += [syms[r].lib() for r in placed]
    lib.append(')')
    (KDIR / "wc.kicad_sym").write_text("\n".join(lib) + "\n")
    (KDIR / "sym-lib-table").write_text(
        '(sym_lib_table\n  (version 7)\n  (lib (name "wc")(type "KiCad")(uri "${KIPRJMOD}/wc.kicad_sym")(options "")(descr "generated"))\n)\n')
    pro = KDIR / f"{PROJECT}.kicad_pro"
    if not pro.exists():
        pro.write_text(json.dumps({"meta": {"filename": pro.name, "version": 3},
                                   "schematic": {"legacy_lib_dir": "", "legacy_lib_list": []},
                                   "sheets": [], "text_variables": {}}, indent=2) + "\n")
    print("kicad: wrote", len(SHEETS) + 1, "sheets,", len(placed), "symbols")


if __name__ == "__main__":
    main()
