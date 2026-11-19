#!/usr/bin/env python3
"""ERC (kicad-cli) + KiCad's own netlist compared pin by pin with design.nets().
Exports PDF, per-sheet SVG and A4 PNGs to out/kicad/. Exit status 1 on any difference."""
import pathlib
import subprocess
import sys
import xml.etree.ElementTree as ET

import design as d
from gen_kicad import KDIR, PROJECT, SKIP, SHEETS

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "out" / "kicad"


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    sch = KDIR / f"{PROJECT}.kicad_sch"
    rpt = OUT / "erc.rpt"
    subprocess.run(["kicad-cli", "sch", "erc", "--severity-all", "--format", "report", "-o", str(rpt),
                    str(sch)], check=True, capture_output=True)
    text = rpt.read_text()
    viol = [l for l in text.splitlines() if l.startswith("[")]
    sheets = text.count("***** Sheet")
    print(f"ERC: {len(viol)} violations on {sheets} sheets")
    ok = not viol and sheets == len(SHEETS) + 1
    xml = OUT / "netlist.xml"
    subprocess.run(["kicad-cli", "sch", "export", "netlist", "--format", "kicadxml", "-o", str(xml),
                    str(sch)], check=True, capture_output=True)
    knets = {}
    for net in ET.parse(xml).getroot().iter("net"):
        name = net.get("name").lstrip("/")
        knets[name] = sorted(f"{n.get('ref')}.{n.get('pin')}" for n in net.iter("node"))
    want = {}
    for name, members in d.nets().items():
        m = sorted(x for x in members if x.split(".")[0] not in SKIP)
        if m:
            want[name] = m
    # KiCad names single-pin / unconnected nets itself: compare only real nets
    knets = {k: v for k, v in knets.items() if not k.startswith("unconnected-")}
    for name in sorted(set(want) | set(knets)):
        a, b = want.get(name), knets.get(name)
        if a != b:
            ok = False
            print(f"NET MISMATCH {name}:\n  design {a}\n  kicad  {b}")
    npins = sum(len(v) for v in want.values())
    print(f"netlist: {len(want)} nets / {npins} pins in design, {len(knets)} nets in KiCad:",
          "IDENTICAL" if ok else "DIFFERENT")
    for old in list(OUT.glob("*.svg")) + list(OUT.glob("sheet-*.png")):
        old.unlink()
    subprocess.run(["kicad-cli", "sch", "export", "pdf", "--no-background-color", "-o", str(OUT / f"{PROJECT}.pdf"), str(sch)],
                   check=True, capture_output=True)
    subprocess.run(["kicad-cli", "sch", "export", "svg", "--no-background-color", "-o", str(OUT), str(sch)],
                   check=True, capture_output=True)
    subprocess.run(["pdftoppm", "-r", "200", "-png", str(OUT / f"{PROJECT}.pdf"), str(OUT / "sheet")],
                   check=True)
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
