# wc-hardware: wheelchair prototype interconnect (BeagleBone AI-64)

Work in progress (subject s-8d45f1a0). Everything is generated from two Python files:

* `hw/pins.py`: AI-64 pin allocation (header pin, SoC ball, mux mode, pad).
* `hw/design.py`: parts and every wire / solder joint.

```sh
python3 -m venv .venv && .venv/bin/pip install wireviz pyyaml pillow   # + apt: graphviz librsvg2-bin
.venv/bin/python hw/gen_wireviz.py   # wiring/*.yml + out/wiring/*.svg|png|pdf (A4 landscape)
.venv/bin/python hw/gen_docs.py      # docs/pin-allocation.md, docs/board-links.md, docs/netlist.md, bom/
```

Outputs: `docs/pin-allocation.md`, `out/wiring/` (off-board wiring diagrams 1-9),
`docs/board-links.md` (logic board build list), `bom/bom.csv`.
