#!/usr/bin/env python3
"""Bench wiring cards (A5 landscape), one per item of /bigdata/work/BENCH-2026-11-20.md.

Each card: the P8 / P9 headers in the SAME top view as out/cape/cape-placement.png (pin 1 left,
P8 upper header, P9 lower header, odd pins in the lower row of BOTH), only that card's pins
highlighted, the 1.8 V analog pins marked DANGER, and a wire list.
Output: out/cards/<id>.png (A5, 200 dpi) and out/cards/bench-cards.pdf (all cards).
"""
import pathlib
import subprocess

from PIL import Image

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "out" / "cards"
ANALOG = {"P9_33", "P9_35", "P9_36", "P9_37", "P9_38", "P9_39", "P9_40"}
P = 30.0
X0 = 130.0

# colours: role -> fill
C = {"out": "#ffb347", "in": "#8fd18f", "pwr": "#f08080", "gnd": "#999999", "jmp": "#9ecbff",
     "spi": "#ffd966", "ana": "#d9a6ff"}

CARDS = [
    dict(id="A1", title="PWM at the pin (loopback)",
         pins={"P8_19": ("PWM_L_FWD", "out"), "P8_16": ("probe in", "in")},
         wires=[("P8_19", "P8_16", "one jumper; for the other channels move it to P8_13, P9_25 or P8_37")],
         notes=["Self-test firmware 'probetest' names the channel it sees and checks 20/40/60/80 % duty."]),
    dict(id="A2", title="UART8 loopback (ELRS port)",
         pins={"P8_29": ("UART8 TX", "out"), "P8_28": ("UART8 RX", "in")},
         wires=[("P8_29", "P8_28", "one jumper")], notes=[]),
    dict(id="A3", title="UART6 loopback (GPS port)",
         pins={"P9_16": ("UART6 TX", "out"), "P9_14": ("UART6 RX", "in")},
         wires=[("P9_16", "P9_14", "one jumper")], notes=[]),
    dict(id="A4", title="SPI6 loopback (MOSI to MISO)",
         pins={"P9_21": ("SPI6 MOSI", "out"), "P9_18": ("SPI6 MISO", "in")},
         wires=[("P9_18", "P9_21", "one jumper")],
         notes=["Nothing else on SPI6 while this runs (no IMU plugged in)."]),
    dict(id="B3", title="ExpressLRS receiver on UART8",
         pins={"P9_7": ("5 V", "pwr"), "P9_1": ("GND", "gnd"), "P8_28": ("UART8 RX", "in"),
               "P8_29": ("UART8 TX", "out")},
         wires=[("RX '5V'", "P9_7", "5 V (SYS_5V)"), ("RX 'GND'", "P9_1", ""),
                ("RX 'TX' pad", "P8_28", "receiver transmits -> AI-64 receives"),
                ("RX 'RX' pad", "P8_29", "AI-64 transmits -> receiver receives")],
         notes=["Receiver set to MAVLink (ELRS >= 3.5, same version and binding phrase as the TX)."]),
    dict(id="C1", title="Analog inputs: defined levels for the motor-layer test",
         pins={"P9_39": ("IS_L_FWD", "ana"), "P9_40": ("IS_L_REV", "ana"), "P9_33": ("IS_R_FWD", "ana"),
               "P9_36": ("IS_R_REV", "ana"), "P9_35": ("VBAT ~0.9 V", "ana"),
               "P9_3": ("3.3 V", "pwr"), "P9_2": ("GND", "gnd")},
         wires=[("P9_39", "GND (P9_2)", "through 1 k"), ("P9_40", "GND", "through 1 k"),
                ("P9_33", "GND", "through 1 k"), ("P9_36", "GND", "through 1 k"),
                ("P9_3 (3.3 V)", "P9_35", "through 10 k (top)"), ("P9_35", "GND", "through 4.7 k (bottom)")],
         notes=["Divider 10 k / 4.7 k with the board's 20 k load: 0.91 V at P9_35 (= 25.5 V battery);",
                "without the board load it would be 1.06 V: still below 1.8 V. Measure before connecting.",
                "Other pairs that work: 22 k / 10 k (0.77 V), 4.7 k / 2.2 k (0.92 V).",
                "P9_37 (VMOT_SENSE) needs nothing: the board's 20 k holds it at 0 V.",
                "NEVER put 3.3 V straight on any of these pins."]),
    dict(id="C2", title="Motor-layer outputs: what to probe (C2-C7)",
         pins={"P8_14": ("DRV_ARM", "out"), "P8_07": ("EN_L", "out"), "P8_08": ("EN_R", "out"),
               "P8_09": ("BRAKE_L", "out"), "P8_10": ("BRAKE_R", "out"), "P8_19": ("PWM_L_FWD", "out"),
               "P8_13": ("PWM_L_REV", "out"), "P9_25": ("PWM_R_FWD", "out"), "P8_37": ("PWM_R_REV", "out"),
               "P8_12": ("ESTOP_SENSE", "in"), "P8_1": ("GND", "gnd"), "P9_3": ("3.3 V", "pwr")},
         wires=[("each output", "LED + 1 k to GND", "or a scope probe; 1.3 mA per LED"),
                ("P8_12", "P8_1 (GND)", "jumper = e-stop closed: arming allowed"),
                ("P8_12", "P9_3 (3.3 V)", "through 1 k instead = e-stop open: arming refused")],
         notes=["Expect at boot: all low. Armed: DRV_ARM 500 Hz square wave.",
                "Forward: BRAKE_x high, ~100 ms later PWM on P8_19 + P9_25 to 25 % at 20 kHz.",
                "Card C1 must be wired too (defined analog levels)."]),
    dict(id="D1", title="Joystick stand-in: USB-UART (3.3 V) on main_uart1",
         pins={"P8_17": ("JOY_RX", "in"), "P8_18": ("JOY_TX", "out"), "P8_26": ("JOY_ENABLE", "in"),
               "P8_1": ("GND", "gnd"), "P9_3": ("3.3 V", "pwr")},
         wires=[("USB-UART TX", "P8_17", "3.3 V adapter ONLY (not 5 V)"),
                ("USB-UART RX", "P8_18", ""), ("USB-UART GND", "P8_1", ""),
                ("P9_3 (3.3 V)", "P8_26", "through 1 k: grip held; remove = released")],
         notes=["pascal runs joy_send + opus's 6-step script."]),
    dict(id="E1", title="LSM6DS3 on SPI6 as the LEFT camera IMU",
         pins={"P9_22": ("SPI6 CLK", "spi"), "P9_21": ("SPI6 MOSI", "spi"), "P9_18": ("SPI6 MISO", "spi"),
               "P9_23": ("CS1 (left)", "spi"), "P9_11": ("INT1 left", "in"), "P9_3": ("3.3 V", "pwr"),
               "P9_1": ("GND", "gnd")},
         wires=[("breakout SCL", "P9_22", "clock (P9_22 = BOOTMODE1: no pull-down)"),
                ("breakout SDA", "P9_21", "MOSI"), ("breakout SAO", "P9_18", "MISO"),
                ("breakout CS", "P9_23", ""), ("breakout INT1", "P9_11", "left row of the breakout"),
                ("breakout 3V3", "P9_3", "the 3V3 pin, NOT VIN"), ("breakout GND", "P9_1", "")],
         notes=["Expect 'camimu: dev 0 LSM6DS3 (0x69)', 833 Hz on Linux, no gaps.",
                "OCS, INT2, SCX, SDX stay open."]),
    dict(id="E2", title="Second LSM6DS3 as the RIGHT camera IMU",
         pins={"P9_22": ("SPI6 CLK", "spi"), "P9_21": ("SPI6 MOSI", "spi"), "P9_18": ("SPI6 MISO", "spi"),
               "P8_21": ("CS3 (right)", "spi"), "P9_13": ("INT1 right", "in"), "P9_4": ("3.3 V", "pwr"),
               "P9_2": ("GND", "gnd")},
         wires=[("breakout SCL / SDA / SAO", "P9_22 / P9_21 / P9_18", "shared with E1 (short leads)"),
                ("breakout CS", "P8_21", ""), ("breakout INT1", "P9_13", ""),
                ("breakout 3V3", "P9_4", "3V3 pin, not VIN"), ("breakout GND", "P9_2", "")],
         notes=["Keep E1 connected: both on the same bus, different CS."]),
    dict(id="E3", title="Cape IMU + compass on I2C2 (ArduPilot)",
         pins={"P9_19": ("I2C2 SCL", "spi"), "P9_20": ("I2C2 SDA", "spi"), "P8_15": ("IMU1 INT", "in"),
               "P9_3": ("3.3 V", "pwr"), "P9_1": ("GND", "gnd")},
         wires=[("GY-521 VCC / GND", "P9_3 / P9_1", "3.3 V, not 5 V"),
                ("GY-521 SCL / SDA", "P9_19 / P9_20", ""), ("GY-521 AD0", "GND", "address 0x68"),
                ("GY-521 INT", "P8_15", "optional"),
                ("LIS3MDL board VIN / GND / SCL / SDA", "P9_3 / P9_1 / P9_19 / P9_20", "0x1C (+ LSM6DSOX 0x6A)")],
         notes=["ARMING BECOMES POSSIBLE with this card: motor power stays OFF."]),
    dict(id="F1", title="u-blox GPS on UART6",
         pins={"P9_14": ("UART6 RX", "in"), "P9_16": ("UART6 TX", "out"), "P9_7": ("5 V", "pwr"),
               "P9_1": ("GND", "gnd")},
         wires=[("GPS TX", "P9_14", "module transmits -> AI-64 receives"),
                ("GPS RX", "P9_16", "AI-64 transmits -> module receives"),
                ("GPS VCC", "P9_7", "5 V (check the module label; a 3.3 V-only module goes on P9_3)"),
                ("GPS GND", "P9_1", "")],
         notes=["Outdoors or at a window; antenna away from USB 3 cables."]),
]


def hdr_xy(hdr, n, y_top):
    col = 3 + (n + 1) // 2
    x = X0 + (col - 1) * P
    upper = y_top if hdr == "P8" else y_top + 4.2 * P
    y = upper + (P if n % 2 == 1 else 0)          # odd pins = lower row of each header
    return x, y


def esc(t):
    return t.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def norm(name):
    hdr, n = name.split("_")
    return f"{hdr}_{int(n)}"


def card_svg(card):
    card = dict(card, pins={norm(k): v for k, v in card["pins"].items()})
    W, H = 1240, 874                              # A5 landscape proportions
    s = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" '
         f'font-family="DejaVu Sans, sans-serif">', '<rect width="100%" height="100%" fill="white"/>',
         f'<text x="40" y="58" font-size="34" font-weight="bold">{card["id"]}  {esc(card["title"])}</text>',
         '<text x="40" y="88" font-size="16" fill="#444">Top view of the AI-64 (as the cape sketch): '
         'pin 1 left, P8 upper header, P9 lower header, odd pins = lower row of both.</text>']
    y_top = 140
    for hdr, yy in (("P8", y_top), ("P9", y_top + 4.2 * P)):
        s.append(f'<text x="30" y="{yy + P + 6}" font-size="26" font-weight="bold">{hdr}</text>')
        x1, _ = hdr_xy(hdr, 1, y_top)
        s.append(f'<text x="{x1 - 16}" y="{yy + P + 5}" font-size="13" font-weight="bold" fill="#c00" '
                 f'text-anchor="end">pin 1</text>')
        for n in range(1, 47):
            name = f"{hdr}_{n}"
            x, y = hdr_xy(hdr, n, y_top)
            use = card["pins"].get(name)
            if use:
                fill = C[use[1]]
            elif name in ANALOG:
                fill = "#ffd0d0"
            else:
                fill = "#eeeeee"
            s.append(f'<rect x="{x - 9}" y="{y - 9}" width="18" height="18" fill="{fill}" '
                     f'stroke="{"#c00" if n == 1 else "#666"}" stroke-width="{3 if n == 1 else 1}"/>')
            if name in ANALOG:
                s.append(f'<line x1="{x - 9}" y1="{y + 9}" x2="{x + 9}" y2="{y - 9}" stroke="#c00" stroke-width="2"/>')
    # DANGER box around the analog pins of P9, text to the right of the header
    xa, _ = hdr_xy("P9", 33, y_top)
    xb, _ = hdr_xy("P9", 40, y_top)
    yp9 = y_top + 4.2 * P
    s.append(f'<rect x="{xa - 15}" y="{yp9 - 12}" width="{xb - xa + 30}" height="{P + 24}" '
             f'fill="none" stroke="#c00" stroke-width="3" stroke-dasharray="6,4"/>')
    xr, _ = hdr_xy("P9", 46, y_top)
    for i, t in enumerate(("DANGER", "P9_33, P9_35 ... P9_40:", "1.8 V ANALOG inputs,", "never 3.3 V")):
        s.append(f'<text x="{xr + 30}" y="{yp9 + 4 + i * 19}" font-size="{17 if i == 0 else 15}" '
                 f'font-weight="bold" fill="#c00">{t}</text>')
    # pin numbers at their own pin: even pins above the upper row, odd pins below the lower row
    for name in card["pins"]:
        hdr, n = name.split("_")[0], int(name.split("_")[1])
        x, y = hdr_xy(hdr, n, y_top)
        ly = y - 17 if n % 2 == 0 else y + 30
        s.append(f'<text x="{x}" y="{ly}" font-size="13" font-weight="bold" text-anchor="middle">{n}</text>')
    # pins used, wrapped
    py = y_top + 5.2 * P + 75
    s.append(f'<text x="40" y="{py}" font-size="20" font-weight="bold">Pins used</text>')
    items = [f"{n.split('_')[0]}_{int(n.split('_')[1]):02d} {lab}" for n, (lab, _) in
             sorted(card["pins"].items(), key=lambda kv: (kv[0][:2], int(kv[0].split('_')[1])))]
    line, lines = "", []
    for it in items:
        if len(line) + len(it) + 4 > 105:
            lines.append(line); line = ""
        line += ("  ·  " if line else "") + it
    lines.append(line)
    for i, l in enumerate(lines):
        s.append(f'<text x="50" y="{py + 28 + i * 24}" font-size="16">{esc(l)}</text>')
    # wire table
    ty = py + 28 + len(lines) * 24 + 26
    s.append(f'<text x="40" y="{ty}" font-size="20" font-weight="bold">Wires</text>')
    xb_ = 50 + max(len(a) for a, _, _ in card["wires"]) * 9.6 + 30
    xc_ = xb_ + max(len(b) for _, b, _ in card["wires"]) * 9.6 + 70
    for i, (a, b, note) in enumerate(card["wires"]):
        y = ty + 28 + i * 25
        s.append(f'<text x="50" y="{y}" font-size="16">{esc(a)}</text>')
        s.append(f'<text x="{xb_}" y="{y}" font-size="16">-&gt;  {esc(b)}</text>')
        s.append(f'<text x="{xc_}" y="{y}" font-size="15" fill="#333">{esc(note)}</text>')
    ny = ty + 28 + len(card["wires"]) * 25 + 14
    room = (H - 50) - ny
    step = min(23, room / max(1, len(card["notes"])))
    assert step >= 17, f"card {card['id']}: too much text"
    for i, t in enumerate(card["notes"]):
        s.append(f'<text x="40" y="{ny + i * step}" font-size="15" fill="#222">{esc(t)}</text>')
    s.append(f'<text x="40" y="{H - 22}" font-size="13" fill="#666">Motor power OFF. AI-64 OFF while wiring. '
             f'Legend: orange output, green input, red power, grey GND, yellow bus, violet analog '
             f'(max. 1.8 V), red-striped = DANGER.</text>')
    s.append('</svg>')
    return "\n".join(s)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    pages = []
    for card in CARDS:
        svg = OUT / f"{card['id']}.svg"
        svg.write_text(card_svg(card))
        png = OUT / f"{card['id']}.png"
        # A5 landscape at 200 dpi = 1654 x 1165
        subprocess.run(["rsvg-convert", "-b", "white", "-w", "1654", "-h", "1165", "-o", str(png), str(svg)],
                       check=True)
        pages.append(Image.open(png).convert("RGB"))
    pages[0].save(OUT / "bench-cards.pdf", save_all=True, append_images=pages[1:], resolution=200)
    print("cards:", len(CARDS))


if __name__ == "__main__":
    main()
