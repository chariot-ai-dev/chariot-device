#!/usr/bin/env python3
"""DRAFT M.2 microphone card + mic board -> kicad/mic-card/ (same generator and checks as the
main schematic), exports to out/mic-card/."""
import pathlib
import sys

import gen_kicad as g
import check_kicad as c
import mic_design

ROOT = pathlib.Path(__file__).resolve().parent.parent
SHEETS = [
    ("m2-card", "DRAFT M.2 mic card: PCM1865, McASP10 TDM, I2C0",
     ["J1", "U2", "C9", "C10", "C11", "FB1", "C1", "C2", "U1", "C3", "C4", "C5", "C6", "C7", "C8",
      "R1", "R2", "R3", "R4", "R5", "R6"]),
    ("m2-inputs", "DRAFT M.2 mic card: inputs, 9.7 kHz anti-alias",
     ["J2", "D1"] + [f"{p}{n}{leg}" for n in range(1, 5) for p in ("CA", "RA") for leg in ("P", "M")]
     + [f"CF{n}" for n in range(1, 5)]),
    ("mic-board", "DRAFT mic board: ICS-40730, LDO, buffer",
     ["JM1", "FBM1", "CM1", "UM1", "CM2", "MK1", "CM3", "UM2", "CM4", "RM1", "RM2"]),
]
for mod in (g, c):
    mod.d = mic_design
    mod.KDIR = ROOT / "kicad" / "mic-card"
    mod.PROJECT = "mic-card"
    mod.SHEETS = SHEETS
    mod.SKIP = set()
g.TITLE = "DRAFT microphone card for the AI-64 M.2 slot (ODAS)"
g.COMPANY = "wc-hardware: draft for the user's decision, no layout"
g.SOURCE = "hw/mic_design.py"
g.NOTE2 = "DRAFT. Source: hw/mic_design.py. PCM1865 pins: TI SLAS831D; M.2 pins: AI-64 Rev B1 sheet 23."
c.OUT = ROOT / "out" / "mic-card"
g.main()
try:
    c.main()
except SystemExit as e:
    sys.exit(e.code)
