#!/usr/bin/env python3
"""Placement sketch of the soldered proto cape -> out/cape/cape-placement.svg|png|pdf
and docs/cape-placement.md.

ASSUMED board: a BeagleBone proto cape with a 30 x 15 grid of 2.54 mm holes between
the P9 header (top edge in the drawing) and the P8 header (bottom edge); header
position n/n+1 sits above grid column 3 + (n+1)//2.  Check your cape: shift the
block if its grid differs.  Every hole is used by one part only (checked here).
"""
import pathlib
import subprocess

import design as d
from pins import PINS
from gen_wireviz import a4

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "out" / "cape"
COLS, ROWS = 30, 15
P = 22.0            # px per 2.54 mm
X0, Y0 = 150.0, 360.0

# ref: (col, row, orientation, holes per pin step, [pin order])  h = along a row, v = down a column
TWO = lambda c, r, o="h": (c, r, o, 3)
PLACE = {
    # sensors / radio connectors
    "J8": (1, 1, "v", 1), "J9": (30, 1, "v", 1), "J10": (3, 1, "h", 1),
    "J7": (1, 10, "v", 1), "J6": (30, 9, "v", 1),
    "R32": TWO(3, 3), "R33": TWO(3, 4), "R30": TWO(13, 7), "R31": TWO(13, 8),
    # sense
    "R10A": TWO(10, 2), "R10B": TWO(14, 2), "C10": TWO(18, 2), "D10": TWO(22, 2),
    "R11A": TWO(10, 3), "R11B": TWO(14, 3), "C11": TWO(18, 3), "D11": TWO(22, 3),
    "R12A": TWO(10, 4), "R12B": TWO(14, 4), "C12": TWO(18, 4), "D12": TWO(22, 4),
    "R13A": TWO(10, 5), "R13B": TWO(14, 5), "C13": TWO(18, 5), "D13": TWO(22, 5),
    "R20": TWO(10, 6), "R21": TWO(14, 6), "C20": TWO(18, 6),
    "R22": TWO(17, 7), "R23": TWO(17, 8), "C21": TWO(10, 1), "R8": TWO(3, 5), "R9": TWO(3, 6),
    # driver connectors, level shifter, dead-man
    "J2": (3, 7, "2x4", 1), "J3": (8, 7, "2x4", 1),
    "U1": (3, 13, "dip", 1), "RN1": (3, 14, "h", 1), "RN2": (4, 9, "h", 1),
    "C3": TWO(2, 10, "v"), "C5": (13, 15, "h", 1),
    "U3": (13, 13, "dip", 1), "R1": TWO(13, 14), "R3": TWO(20, 15), "R2": TWO(13, 9),
    "C6": TWO(17, 9), "C7": TWO(16, 15),
    # brakes + e-stop sense
    "J4": (20, 14, "h", 2), "Q1": (22, 12, "h", 1), "Q2": (26, 12, "h", 1),
    "R4": TWO(21, 11), "R5": TWO(25, 11), "D3": TWO(21, 10), "D4": TWO(25, 10),
    "U2": (22, 9, "dip", 1), "R6": TWO(24, 9), "D5": TWO(24, 8), "R7": TWO(24, 7), "C4": TWO(24, 6),
}
COLOUR = {"conn": "#cfeccf", "ahct541": "#333", "hct123": "#333", "opto": "#333", "rnet": "#f3d38a",
          "r": "#e9d7b0", "c": "#b9d7ef", "cpol": "#8fb7dd", "diode": "#f0b0b0", "diode2": "#f0b0b0",
          "nmos": "#888"}


def holes(ref):
    """-> [(pin id, col, row)]"""
    c, r, o, step = PLACE[ref]
    pins = [pid for pid, _ in d.PARTS[ref].pins]
    n = len(pins)
    if o == "h":
        return [(p, c + i * step, r) for i, p in enumerate(pins)]
    if o == "v":
        return [(p, c, r + i * step) for i, p in enumerate(pins)]
    if o == "2x4":      # IDC numbering: odd pins top row, even pins bottom row
        return [(p, c + i // 2, r + i % 2) for i, p in enumerate(pins)]
    if o == "dip":      # pin 1 bottom-left, counter-clockwise, rows 3 apart
        half = n // 2
        return ([(p, c + i, r) for i, p in enumerate(pins[:half])]
                + [(p, c + half - 1 - i, r - 3) for i, p in enumerate(pins[half:])])
    raise ValueError(o)


def xy(col, row):
    return X0 + (col - 1) * P, Y0 + (row - 1) * P


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    cape = [r for r, p in d.PARTS.items() if p.where == "cape" and r not in ("BB", "IMU1", "IMU2")]
    assert set(cape) == set(PLACE), (set(cape) ^ set(PLACE))
    used = {}
    for ref in PLACE:
        hs = holes(ref)
        cs, rs = [h[1] for h in hs], [h[2] for h in hs]
        # a part also blocks the holes between its pins
        for c in range(min(cs), max(cs) + 1):
            for r in range(min(rs), max(rs) + 1):
                assert 1 <= c <= COLS and 1 <= r <= ROWS, f"{ref} off the board"
                assert (c, r) not in used, f"{ref} collides with {used[(c, r)]} at {c},{r}"
                used[(c, r)] = ref
    W, H = X0 + COLS * P + 150, Y0 + ROWS * P + 290
    s = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W:.0f}" height="{H:.0f}" '
         f'viewBox="0 0 {W:.0f} {H:.0f}" font-family="DejaVu Sans, sans-serif">',
         f'<rect width="100%" height="100%" fill="white"/>',
         f'<text x="{X0-110}" y="34" font-size="24" font-weight="bold">Proto cape placement sketch '
         f'(top view, component side)</text>',
         f'<text x="{X0-110}" y="58" font-size="14">Assumed grid 30 x 15 holes at 2.54 mm between the '
         f'headers: adapt to your cape.</text>',
         f'<text x="{X0-110}" y="78" font-size="14">Wire links: docs/board-links.md. Holes and nets: '
         f'docs/cape-placement.md. Black dot = pin 1.</text>',
         f'<rect x="{X0-P*1.2}" y="{Y0-P*3.6}" width="{(COLS+1.4)*P}" height="{(ROWS+6.2)*P}" rx="14" '
         f'fill="#f4f8f1" stroke="#467" stroke-width="2"/>']
    # headers
    by_hdr = {f"{p.hdr}_{p.num}": p.signal for p in PINS}
    by_hdr.update({"P9_1": "GND", "P9_2": "GND", "P8_1": "GND", "P8_2": "GND", "P9_3": "3V3",
                   "P9_4": "3V3", "P9_7": "SYS_5V", "P9_8": "SYS_5V", "P9_34": "GND"})
    for hdr, ybase, sign in (("P9", Y0 - 2.6 * P, -1), ("P8", Y0 + (ROWS + 0.6) * P, 1)):
        s.append(f'<text x="{X0 - 100}" y="{ybase + P*0.9}" font-size="20" font-weight="bold">{hdr}</text>')
        for n in range(1, 47):
            col = 3 + (n + 1) // 2
            # odd pins on the outer row for P9 (top) / inner row for P8: drawn odd = row nearer the board edge
            outer = (n % 2 == 1)
            x = xy(col, 1)[0]
            y = ybase + (0 if (outer == (sign < 0)) else P)
            name = f"{hdr}_{n}"
            sig = by_hdr.get(name)
            s.append(f'<rect x="{x-7}" y="{y-7}" width="14" height="14" fill="{"#ffb347" if sig else "#ddd"}" '
                     f'stroke="#555"/>')
        # one label per header column (two pins)
        for col in range(1, 24):
            n1, n2 = 2 * col - 1, 2 * col
            s1, s2 = by_hdr.get(f"{hdr}_{n1}"), by_hdr.get(f"{hdr}_{n2}")
            if not (s1 or s2):
                continue
            if s1 and s2:
                txt = f"{n1}+{n2} {s1}" if s1 == s2 else f"{n1} {s1} / {n2} {s2}"
            else:
                txt = f"{n1} {s1}" if s1 else f"{n2} {s2}"
            lx = xy(col + 3, 1)[0]
            ly, rot = (ybase - 14, -55) if sign < 0 else (ybase + P + 20, 55)
            s.append(f'<text x="{lx}" y="{ly}" font-size="11" transform="rotate({rot} {lx} {ly})">{txt}</text>')
    # grid
    for c in range(1, COLS + 1):
        x, _ = xy(c, 1)
        if c % 5 == 0 or c == 1:
            s.append(f'<text x="{x}" y="{Y0 - 14}" font-size="10" text-anchor="middle" fill="#789">{c}</text>')
        for r in range(1, ROWS + 1):
            _, y = xy(c, r)
            s.append(f'<circle cx="{x}" cy="{y}" r="2.6" fill="#b9c4b4"/>')
    for r in range(1, ROWS + 1):
        s.append(f'<text x="{X0 - 30}" y="{xy(1, r)[1] + 4}" font-size="10" text-anchor="end" '
                 f'fill="#789">{r}</text>')
    # parts
    for ref in PLACE:
        hs = holes(ref)
        xs = [xy(c, r)[0] for _, c, r in hs]
        ys = [xy(c, r)[1] for _, c, r in hs]
        kind = d.PARTS[ref].kind
        fill = COLOUR.get(kind, "#ddd")
        dark = fill in ("#333", "#888")
        pad = 8
        s.append(f'<rect x="{min(xs)-pad}" y="{min(ys)-pad}" width="{max(xs)-min(xs)+2*pad}" '
                 f'height="{max(ys)-min(ys)+2*pad}" rx="4" fill="{fill}" stroke="#333" opacity="0.92"/>')
        for i, (pid, c, r) in enumerate(hs):
            x, y = xy(c, r)
            s.append(f'<circle cx="{x}" cy="{y}" r="3.4" fill="{"black" if i == 0 else "white"}" stroke="#222"/>')
        cx, cy = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
        vertical = (max(ys) - min(ys)) > (max(xs) - min(xs))
        small = (max(xs) - min(xs)) < 3 * P and not vertical
        tx, ty = (cx, cy + 4)
        if PLACE[ref][2] == "h" and len(hs) > 2 or kind in ("r", "c", "cpol", "diode", "diode2"):
            ty = cy + 4
        rot = f' transform="rotate(-90 {tx} {ty})"' if vertical else ""
        s.append(f'<text x="{tx}" y="{ty}" font-size="11.5" font-weight="bold" text-anchor="middle" '
                 f'fill="{"white" if dark else "black"}" paint-order="stroke" stroke="{fill}" stroke-width="5"{rot}>{ref}</text>')
    notes = ["IMU 1 (GY-521) plugs into J8 and overhangs the left edge; IMU 2 plugs into J9 and overhangs the right edge.",
             "J4 = 6-way 5.08 mm screw terminal (24 V side): wires leave over the P8 edge. Q1 / Q2 stand upright (TO-220).",
             "Orange header pins are used; every other header pin stays unconnected."]
    for i, t in enumerate(notes):
        s.append(f'<text x="{X0-110}" y="{H-70+i*20}" font-size="13">{t}</text>')
    s.append('</svg>')
    svg = OUT / "cape-placement.svg"
    svg.write_text("\n".join(s))
    a4(svg, OUT / "cape-placement.png", OUT / "cape-placement.pdf")
    # table
    nets_of = {m: n for n, ms in d.nets().items() for m in ms}
    md = ["<!-- GENERATED by hw/gen_cape.py: do not edit -->", "# Proto cape placement\n",
          "Grid: column 1-30 (left to right), row 1-15 (row 1 next to the P9 header). "
          "See `out/cape/cape-placement.png`. Assumed grid: adapt to the cape you buy.\n",
          "| Part | Value | Pin: hole (col,row) = net |", "|---|---|---|"]
    for ref in sorted(PLACE, key=lambda r: (PLACE[r][1], PLACE[r][0])):
        p = d.PARTS[ref]
        cells = ", ".join(f"{pid}: ({c},{r}) = {nets_of.get(f'{ref}.{pid}', 'n.c.')}" for pid, c, r in holes(ref))
        md.append(f"| {ref} | {p.value or p.name} | {cells} |")
    (ROOT / "docs/cape-placement.md").write_text("\n".join(md) + "\n")
    print("cape: placed", len(PLACE), "parts,", len(used), "holes of", COLS * ROWS)


if __name__ == "__main__":
    main()
