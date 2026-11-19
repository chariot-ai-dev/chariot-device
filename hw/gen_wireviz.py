#!/usr/bin/env python3
"""design.py -> wiring/<diagram>.yml (WireViz input) -> out/wiring/*.svg|png|pdf|bom.tsv

One diagram per subsystem.  Wires between the same two parts with the same
gauge are drawn as one bundle; a part shows only the pins used in the diagram.
"""
import collections
import pathlib
import subprocess
import sys

import yaml

import design as d
from pins import BY_HEADER

ROOT = pathlib.Path(__file__).resolve().parent.parent
WIRING = ROOT / "wiring"
OUT = ROOT / "out" / "wiring"

# column of a part in the left-to-right drawing
RANK_WHERE = {"board": 0, "cape": 1, "power": 3, "vehicle": 4}
RANK_KIND = {"ai64": 0, "rails": 1, "conn": 2, "battery": 0, "fuse": 1, "bus": 2,
             "contactor": 2, "switch_nc": 1, "dcdc": 2, "bts7960": 3, "motor": 4,
             "uartmod": 4, "imu": 4}
# per-diagram overrides (part -> column) where the default reads badly
RANK_DIA = {
    "1-battery": {"BT1": 0, "F1": 1, "S0": 2, "XP": 3, "XN": 1},
    "2-supply": {"XP": 0, "XN": 0, "F2": 1, "PS1": 2, "PS2": 2, "JDC": 3,
                 "X12": 3, "J4": 3},
    "3a-estop-loop": {"XP": 0, "F3": 1, "J4": 1, "S1": 2, "XN": 2, "D1": 2, "F4": 2, "K1": 3},
    "3b-contactor": {"XP": 0, "K1": 1, "XM": 2},
    "9-vision-network": {"X12": 0, "CAM1": 1, "CAM2": 1, "CAM3": 1, "CAM4": 1,
                         "SW1": 2, "ETH": 1, "FAN1": 1, "F2": 3, "F6": 3, "XN": 3},
    "4-motor-power": {"BUS": 0, "XM": 0, "XN": 0, "D2": 1, "M1": 1, "M2": 1, "C1": 2, "C2": 2,
                      "MOT_L": 2, "MOT_R": 2},
    "5a-link-cape-end": {"J2": 0, "J3": 0, "RJ1": 1, "RJ3": 1},
    "5b-link-driver-end": {"RJ2": 0, "RJ4": 0, "M1": 1, "M2": 1},
    "6-brakes": {"J4": 0, "MOT_L": 1, "MOT_R": 1, "F7": 1, "F4": 1, "XN": 2, "XM": 2},
    "7-sensors": {"J8": 0, "J9": 0, "J13": 0, "J10": 0},
    "8-radio": {"J7": 0, "J6": 0},
    "10-camera-imu": {"J11": 0, "J12": 0, "CJ1": 1, "CJ2": 1},
    "11a-joystick-cells": {"LC1": 0, "LC2": 0, "HX1": 1, "HX2": 1},
    "11c-joystick-controller": {"HX1": 0, "HX2": 0, "U10": 1, "LED10": 2, "SW11": 2, "JS1": 2},
    "11d-joystick-grip": {"JS1": 0, "SW10": 1, "R50": 2, "U10": 3},
    "11b-joystick-cable": {"J14": 0, "JS1": 1},
    "12-usb": {"PS1": 0, "USBA": 0, "F8": 1, "HUB1": 2, "U10": 3, "PHONE1": 3},
}

GAUGE_NOTE = {
    d.TRUNK: ("6 mm2", "AWG 10"), d.PWR: ("4 mm2", "AWG 12"), d.AUX: ("0.75 mm2", "AWG 18"),
    d.LEAD: ("0.25 mm2", "AWG 24"),
}
KIND_LABEL = {d.USB: "USB 2.0 cable", d.USBD: "USB cable WITHOUT VBUS (data-only)", d.JOYC: "joystick cable, 6 x 0.25 mm2",
              d.CATH: "Cat5e cable 0.7 m, JST-XH both ends: camera IMU SPI, NOT ETHERNET",
              d.PLUG: "plugged into the socket",
              d.ETHC: "Ethernet 100BASE-TX", d.RIB: "8-way ribbon cable, IDC", d.CAT: "Cat5e patch cable, straight: DRIVER LINK, NOT ETHERNET", d.BRD: "on the logic board: wire link / jumper",
              d.JOIN: "joined directly (no wire)"}


import re
SAFE = re.compile(r"[A-Za-z0-9_]+")
PINMAP = {}


def rank(dia, ref):
    if ref in RANK_DIA.get(dia, {}):
        return RANK_DIA[dia][ref]
    if ref not in d.PARTS:
        return RANK_DIA.get(dia, {}).get(ref.split("_")[0], 0)
    p = d.PARTS[ref]
    if p.kind in RANK_KIND:
        return RANK_KIND[p.kind]
    return RANK_WHERE.get(p.where, 1)


def pin_text(ref, pid):
    p = d.PARTS[ref]
    return p.pin_label(pid)


# per diagram: show several bus bars as one node so that a +/- pair leaves side by side
MERGE = {"4-motor-power": {"XM": "BUS", "XN": "BUS"}}
MERGE_NAME = {"BUS": "Bus bars XM (VMOT) and XN (GND)"}
NODESEP = {}
# per diagram: draw a distribution terminal once per load, next to it (no long fan-out)
SPLIT = {"9-vision-network": {"X12"}}


def build(dia):
    wires = [w for w in d.WIRES if w.dia == dia]
    merge = MERGE.get(dia, {})
    used = collections.OrderedDict()          # ref -> ordered pin ids
    oriented = []
    for w in wires:
        (ar, ap), (br, bp) = w.a.split(".", 1), w.b.split(".", 1)
        if ar in SPLIT.get(dia, ()):
            ar = f"{ar}_{br}"
        elif br in SPLIT.get(dia, ()):
            br = f"{br}_{ar}"
        if ar in merge:
            ar, ap = merge[ar], f"{ar}.{ap}"
        if br in merge:
            br, bp = merge[br], f"{br}.{bp}"
        if rank(dia, ar) > rank(dia, br):
            ar, ap, br, bp = br, bp, ar, ap
        oriented.append((w, ar, ap, br, bp))
        used.setdefault(ar, []).append(ap)
        used.setdefault(br, []).append(bp)

    connectors = collections.OrderedDict()
    for ref in sorted(used, key=lambda r: (rank(dia, r), list(d.PARTS).index(r) if r in d.PARTS else
                                                  list(d.PARTS).index(r.split("_", 1)[1]) if "_" in r and r.split("_", 1)[1] in d.PARTS else -1)):
        if ref in MERGE_NAME:
            partner = {}
            for w, ar, ap, br, bp in oriented:
                for me, mp, o, op in ((ar, ap, br, bp), (br, bp, ar, ap)):
                    if me == ref:
                        opins = [x for x, _ in d.PARTS[o].pins] if o in d.PARTS else []
                        partner[mp] = (list(used).index(o), opins.index(op) if op in opins else 0)
            pids = sorted(dict.fromkeys(used[ref]), key=lambda x: partner[x])
            PINMAP[(dia, ref)] = {x: i + 1 for i, x in enumerate(pids)}
            connectors[ref] = {"type": wrap(MERGE_NAME[ref]), "pins": list(range(1, len(pids) + 1)),
                               "pinlabels": [f"{x} {d.PARTS[x.split('.')[0]].pin_label(x.split('.')[1])}"
                                             for x in pids],
                               "bgcolor": "#EEEEEE", "show_pincount": False}
            continue
        base = ref.split("_")[0] if ref not in d.PARTS else ref
        p = d.PARTS[base]
        pids = [pid for pid, _ in p.pins if pid in used[ref] or p.kind == "fuse"]
        c = {"type": wrap(p.name), "pins": [_pin(x) for x in pids],
             "pinlabels": [pin_text(base, x) for x in pids]}
        if base != ref:
            c["type"] = wrap(f"{base}: terminals {' / '.join(pids)}")
            c["pinlabels"] = [f"{x} {pin_text(base, x)}" for x in pids]
        if (all(str(a) == str(b) for a, b in zip(c["pins"], c["pinlabels"]))
                and all(SAFE.fullmatch(str(x)) for x in pids)):
            del c["pinlabels"]
        if not all(SAFE.fullmatch(str(x)) for x in pids):
            # graphviz port names: number such pins 1..n, keep the label
            PINMAP[(dia, ref)] = {x: i + 1 for i, x in enumerate(pids)}
            c["pins"] = list(range(1, len(pids) + 1))
        if p.value:
            c["subtype"] = p.value
        if p.kind in ("r", "c", "cpol", "diode", "diode2", "tvs", "fuse", "npn", "nmos",
                      "rnet", "opto", "ahct541", "hct123"):
            c["bgcolor"] = "#FFF8DC"
        elif p.kind == "ai64":
            c["bgcolor"] = "#DDEEFF"
        elif p.kind == "conn":
            c["bgcolor"] = "#E0F5E0"
        elif p.kind in ("bus", "rails"):
            c["bgcolor"] = "#EEEEEE"
        if p.where == "cape" and p.kind not in ("imu",):
            c["notes"] = "on the logic board"
        if p.notes:
            c["notes"] = p.notes
        c["show_pincount"] = False
        connectors[ref] = c

    # bundles
    groups = collections.OrderedDict()
    for item in oriented:
        w, ar, ap, br, bp = item
        groups.setdefault((ar, br, w.gauge), []).append(item)
    cables, connections = collections.OrderedDict(), []
    n = 0
    for (ar, br, gauge), items in groups.items():
        n += 1
        name = f"W{n}"
        cab = {"category": "bundle", "wirecount": len(items),
               "colors": [w.color for w, *_ in items],
               "wirelabels": [w.net for w, *_ in items],
               "show_name": False, "show_wirecount": False}
        if gauge in GAUGE_NOTE:
            cab["gauge"] = GAUGE_NOTE[gauge][0]
            cab["notes"] = GAUGE_NOTE[gauge][1]
        else:
            cab["type"] = KIND_LABEL[gauge]
        if gauge == d.CAT:
            cab["gauge"] = "AWG 24"
        if gauge == d.RIB:
            cab["category"] = None
            del cab["category"]
            cab["gauge"] = "0.09 mm2"
        notes = sorted({w.note for w, *_ in items if w.note})
        if notes:
            cab["notes"] = wrap((cab.get("notes", "") + ("; " if cab.get("notes") else "")
                                 + "; ".join(notes)), 30)
        cables[name] = cab
        connections.append([
            {ar: [_pin(PINMAP.get((dia, ar), {}).get(ap, ap)) for _, _, ap, _, _ in items]},
            {name: list(range(1, len(items) + 1))},
            {br: [_pin(PINMAP.get((dia, br), {}).get(bp, bp)) for _, _, _, _, bp in items]},
        ])
    doc = {
        "metadata": {"title": d.DIAGRAMS[dia], "description": f"wc-hardware {dia}"},
        "options": {"fontname": "DejaVu Sans", "bgcolor": "#FFFFFF", "mini_bom_mode": False,
                    "color_mode": "SHORT"},
        "connectors": dict(connectors), "cables": dict(cables), "connections": connections,
    }
    return doc


def wrap(text, width=19):
    """Break long titles: WireViz passes <br/> through to graphviz."""
    import textwrap
    return "<br/>".join(textwrap.wrap(text, width, break_long_words=False))


def clean(o):
    """WireViz does not escape HTML: no <, >, & in any text."""
    if isinstance(o, str):
        return (o.replace(">=", "≥").replace("<=", "≤").replace("->", "→")
                .replace("&", "+").replace("<br/>", "\0").replace("<", "‹").replace(">", "›")
                .replace("\0", "<br/>"))
    if isinstance(o, list):
        return [clean(x) for x in o]
    if isinstance(o, dict):
        return {k: clean(v) for k, v in o.items()}
    return o


def _pin(x):
    return int(x) if str(x).isdigit() else str(x)


def main():
    WIRING.mkdir(exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    only = sys.argv[1:]
    for dia in d.DIAGRAMS:
        if only and dia not in only:
            continue
        yml = WIRING / f"{dia}.yml"
        yml.write_text("# GENERATED by hw/gen_wireviz.py from hw/design.py: do not edit\n"
                       + yaml.safe_dump(clean(build(dia)), sort_keys=False, allow_unicode=True, width=120))
        subprocess.run([str(ROOT / ".venv/bin/wireviz"), "-f", "gt", "-o", str(OUT), str(yml)],
                       check=True, stdout=subprocess.DEVNULL)
        gv = OUT / f"{dia}.gv"
        txt = gv.read_text().replace("ranksep=2", "ranksep=0.3").replace("nodesep=0.33", f"nodesep={NODESEP.get(dia, 0.3)}")
        # the wire rows repeat "REF:pin:label" at both ends: the wire already lands on that pin
        txt = re.sub(r"\n    <td>[^<\n]*:[^<\n]*</td>", "\n    <td></td>", txt)
        gv.write_text(txt)
        svg = OUT / f"{dia}.svg"
        subprocess.run(["dot", "-Tsvg", "-o", str(svg), str(gv)], check=True)
        gv.unlink()
        for t in OUT.glob(f"{dia}*.tsv"):
            t.unlink()   # the BOM comes from hw/gen_docs.py
        w, h = map(float, re.search(r'width="([\d.]+)pt" height="([\d.]+)pt"', svg.read_text()).groups())
        scale = min(1.0, 0.966 * 842 / w, 0.95 * 595 / h)
        font = 14 * scale
        flag = "" if font >= 8.0 else "   <-- UNDER 8 pt on A4"
        print(f"{dia:18s} {w:5.0f} x {h:4.0f} pt  -> printed font {font:4.1f} pt{flag}")
        a4(svg, OUT / f"{dia}.png", OUT / f"{dia}.pdf")


def a4(svg, png, pdf, dpi=200):
    """Fit the SVG on a white A4 landscape page (PNG at `dpi`, and PDF)."""
    W, H = round(11.693 * dpi), round(8.268 * dpi)
    m = round(0.2 * dpi)
    tmp = png.with_suffix(".tmp.png")
    subprocess.run(["rsvg-convert", "-b", "white", "-w", str(W - 2 * m), "-h", str(H - 2 * m),
                    "-a", "-o", str(tmp), str(svg)], check=True)
    from PIL import Image
    im = Image.open(tmp)
    page = Image.new("RGB", (W, H), "white")
    page.paste(im, ((W - im.width) // 2, (H - im.height) // 2))
    page.save(png, dpi=(dpi, dpi))
    page.save(pdf, resolution=dpi)
    tmp.unlink()


if __name__ == "__main__":
    main()
