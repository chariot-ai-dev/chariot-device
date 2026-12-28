# Tooling (all local on taycann, nothing system-wide except the apt packages)

| Tool | Version | Install |
|---|---|---|
| KiCad + kicad-cli | 9.0.9 | `sudo add-apt-repository ppa:kicad/kicad-9.0-releases && sudo apt install kicad kicad-symbols` |
| graphviz, librsvg2-bin, poppler-utils | Ubuntu 24.04 | `sudo apt install graphviz librsvg2-bin poppler-utils` |
| WireViz | 0.4.1 | `python3 -m venv .venv && .venv/bin/pip install -r requirements.txt` (WireViz, PyYAML, pillow and their dependencies, pinned) |

KiCad 3D models (`kicad-packages3d`) for the PCB renders; arduino-cli with the `arduino:avr` and
`esp32:esp32` cores for `make experiments`.

`make pcb` builds the developer-board PCB (`hw/gen_pcb.py`, runs with /usr/bin/python3 for pcbnew):
`kicad/cape-dev/`, `out/pcb/`, `docs/cape-dev-board.md`; it fails on any DRC error except unrouted nets.

`make all` (docs, wiring, kicad, cape, cards) regenerates the main design and fails if ERC reports anything or
if KiCad's own netlist differs from `hw/design.py`. Not in `make all`: the M.2 microphone card
(`.venv/bin/python hw/gen_mic.py`) and the developer-board PCB (`make pcb`).

## How the diagrams are produced

* `hw/gen_wireviz.py`: one WireViz YAML per off-board harness; the graphviz file is post-processed
  (tighter spacing, the redundant `REF:pin` texts on wires removed) and placed on A4 landscape
  at 200 dpi. The script prints the printed font size per diagram and flags anything under 6 pt.
* `hw/gen_kicad.py`: writes the `.kicad_sch` files directly (own symbol library `kicad/wc.kicad_sym`,
  one symbol per part, a stub + global label per pin). No wires are routed, so none can cross.
  It is a net-label schematic: read it together with `docs/board-links.md`.
* `hw/check_kicad.py`: `kicad-cli sch erc` (0 violations required) and
  `kicad-cli sch export netlist` compared pin by pin with `design.nets()`.
* `hw/gen_cape.py`: the proto cape placement sketch, with a hole-collision check.

WireViz draws harnesses well and on-board circuits badly (a first attempt with the level
shifter and its pull-downs was unreadable), so the logic board is documented by the schematic,
the link list and the placement sketch instead.

## KiCad MCP servers (allowed by the user, audited 2026-11-19 before installing)

Both were read at the pinned commit before anything was installed: no network access or
telemetry at start-up, no `shell=True` / `eval`, subprocess calls with argument lists only.

| Server | Repo | Pinned commit | Licence | Role |
|---|---|---|---|---|
| `kicad` | github.com/mixelpixx/KiCAD-MCP-Server | `1e654552f409f9f484034d31ec5ffb0ed2af6a2d` | MIT | authoring / editing (later PCB work) |
| `kicad-inspect` | github.com/Seeed-Studio/kicad-mcp-server | `0b445be8668c00b0d71315e74fa2f180bca686c2` | MIT in pyproject.toml only (no LICENSE file) | independent net tracing |

Restrictions that apply:

* `kicad`: has tools that download from partreel.com, jlcsearch, JLCPCB, Digi-Key, can drive the
  KiCad GUI and install a GUI plugin. Do not call `download_jlcpcb_database`, `*jlcpcb*`,
  `digikey_*`, `*registry_part*`, `install_gui_driver`, `kicad_gui_*`, `launch_kicad_ui`,
  `autoroute*`. No `.env` file in its directory. It writes logs to `~/.kicad-mcp/logs`.
  Very high commit churn upstream: stay on the pinned commit.
* `kicad-inspect`: use the netlist tools (`generate_netlist`, `trace_netlist_connection`); not its
  schematic editor (untested string appends) and not its PCB parser on KiCad 9 boards (issue 33).
  Its three parts-registry tools reach partreel.com: do not call them.

Reproduce (the two directories are git-ignored; the pip freeze of each venv is committed as
`tools/mcp/*-requirements.lock`):

```sh
cd tools/mcp
git clone https://github.com/Seeed-Studio/kicad-mcp-server seeed-kicad-mcp && cd seeed-kicad-mcp
git checkout --detach 0b445be8668c00b0d71315e74fa2f180bca686c2
python3 -m venv --system-site-packages .venv && .venv/bin/pip install . && cd ..
git clone https://github.com/mixelpixx/KiCAD-MCP-Server kicad-mcp-server && cd kicad-mcp-server
git checkout --detach 1e654552f409f9f484034d31ec5ffb0ed2af6a2d
npm ci --ignore-scripts && npm run build          # lockfile-pinned; build = tsc
python3 -m venv --system-site-packages .venv && .venv/bin/pip install -r requirements.txt
```

They are registered in this project's `.mcp.json` only and load at session start.

### MCP cross-check of the netlist (2026-11-19, commit f268a7c)

| Check | Tool | Result |
|---|---|---|
| Whole design, pin by pin | `kicad-inspect.generate_netlist` (KiCad's netlister), its XML compared by script with `design.nets()` | 80 nets / 389 pins on both sides, 0 mismatches |
| Every AI-64 signal against the pin table | `kicad-inspect.get_netlist_nets` (24 signal nets) | each net lands on the header pin of `docs/pin-allocation.md` |
| Sheets brakes-estop, motor-drive, sense | `kicad.list_schematic_nets` (the server's own wire tracer, not kicad-cli) | 17 / 28 / 13 nets, same pins as the design |

Found on the way: `kicad-inspect.trace_netlist_connection` fails on this netlist
("list indices must be integers or slices, not str"); `get_netlist_nets` with a filter does the
same job. The schematic itself is still generated by `hw/gen_kicad.py`; the MCP servers were
used read-only.
