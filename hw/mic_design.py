"""DRAFT: M.2 E-key microphone card (PCM1865 on McASP10, TDM) + the small microphone board.

Feasibility note on s-8d45f1a0 (2026-11-19); this is a schematic draft for the user's later
decision, no layout. Same conventions as design.py: parts with pins, wires between pins;
gen_mic.py turns it into kicad/mic-card/ with the same generator as the main schematic.

PCM1865 pins from TI SLAS831D table 'Pin Functions: PCM1862 ... PCM1865' (TSSOP-30).
AI-64 M.2 E-key pins from the AI-64 Rev B1 schematic sheet 23 (all signals 1.8 V there).
"""
from dataclasses import dataclass


@dataclass
class Part:
    ref: str
    name: str
    pins: list
    kind: str = "module"
    value: str = ""
    desc: str = ""
    where: str = "card"

    def pin_label(self, pid):
        for p, l in self.pins:
            if str(p) == str(pid):
                return l
        raise KeyError(f"{self.ref} has no pin {pid}")


PARTS, WIRES = {}, []


def part(ref, name, pins, **kw):
    assert ref not in PARTS, ref
    PARTS[ref] = Part(ref, name, [(str(a), b) for a, b in pins], **kw)


def two(ref, name, value, a="1", b="2", **kw):
    part(ref, name, [(a, a), (b, b)], value=value, **kw)


@dataclass
class Wire:
    net: str
    a: str
    b: str


def W(net, a, b):
    for end in (a, b):
        ref, pid = end.split(".", 1)
        PARTS[ref].pin_label(pid)
    WIRES.append(Wire(net, a, b))


def nets():
    parent = {}

    def find(x):
        parent.setdefault(x, x)
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x
    for w in WIRES:
        parent[find(w.a)] = find(w.b)
    names, members = {}, {}
    for w in WIRES:
        r = find(w.a)
        names.setdefault(r, set()).add(w.net)
        members.setdefault(r, set()).update((w.a, w.b))
    out = {}
    for r, ns in names.items():
        assert len(ns) == 1, f"one net, several names: {ns}"
        n = next(iter(ns))
        assert n not in out, f"net {n} used twice"
        out[n] = sorted(members[r])
    return out


def unconnected():
    used = {e for w in WIRES for e in (w.a, w.b)}
    return [f"{p.ref}.{pid}" for p in PARTS.values() for pid, _ in p.pins if f"{p.ref}.{pid}" not in used]


# =========================================================================== M.2 card
part("J1", "M.2 E-key card edge (AI-64 slot, only the pins used)",
     [(2, "3.3V"), (4, "3.3V"), (72, "3.3V"), (74, "3.3V"), (8, "I2S_SCK (MCASP10_ACLKX)"),
      (10, "I2S_WS (MCASP10_AFSX)"), (12, "I2S_SD_IN (AXR0, host->card)"),
      (14, "I2S_SD_OUT (AXR3, card->host)"), (58, "I2C_DATA (I2C0, 1.8V)"), (60, "I2C_CLK (I2C0, 1.8V)"),
      (62, "ALERT# (1.8V)"), (56, "W_DISABLE1# (3.3V)"), (1, "GND"), (7, "GND"), (33, "GND"),
      (39, "GND"), (45, "GND"), (51, "GND"), (57, "GND"), (63, "GND"), (69, "GND"), (75, "GND")],
     kind="conn", desc="M.2 2230 E-key card edge, 0.8 mm board, ENIG (VERIFY slot size and standoff)")
part("U1", "PCM1865 4-ch audio ADC, TSSOP-30",
     [(1, "VINL2/VIN1M"), (2, "VINR2/VIN2M"), (3, "VINL1/VIN1P"), (4, "VINR1/VIN2P"), (5, "MICBIAS"),
      (6, "VREF"), (7, "AGND"), (8, "AVDD"), (9, "XO"), (10, "XI"), (11, "LDO"), (12, "DGND"),
      (13, "DVDD"), (14, "IOVDD"), (15, "SCKI"), (16, "LRCK"), (17, "BCK"), (18, "DOUT"),
      (19, "GPIO3/INTC"), (20, "GPIO2/INTB"), (21, "GPIO1/INTA"), (22, "GPIO0"), (23, "SDA"),
      (24, "SCL"), (25, "MS/AD"), (26, "MD0"), (27, "VINL4/VIN4M"), (28, "VINR4/VIN3M"),
      (29, "VINL3/VIN4P"), (30, "VINR3/VIN3P")], kind="ic", value="PCM1865",
     desc="TI PCM1865 (driver snd-soc-pcm186x-i2c); slave, clocks from BCK; TDM 4 slots on DOUT")
part("U2", "1.8 V LDO for IOVDD (3.3 V in)", [(1, "IN"), (2, "GND"), (3, "EN"), (5, "OUT")],
     kind="ic", value="TLV75518", desc="TI TLV75518PDBV, 1.8 V 500 mA, SOT-23-5")
two("FB1", "Ferrite AVDD", "600R@100MHz", kind="r", desc="Ferrite bead 0603")
for ref, val, what in (("C1", "10 uF", "AVDD bulk"), ("C2", "100 nF", "AVDD"), ("C3", "1 uF", "VREF"),
                       ("C4", "10 uF", "LDO pin bulk"), ("C5", "100 nF", "LDO pin"),
                       ("C6", "10 uF", "DVDD bulk"), ("C7", "100 nF", "DVDD"), ("C8", "1 uF", "IOVDD"),
                       ("C9", "1 uF", "U2 in"), ("C10", "1 uF", "U2 out"), ("C11", "10 uF", "3.3 V bulk at J1")):
    two(ref, f"{what}", val, kind="c", desc=f"Ceramic {val} X7R")
for ref, val, what in (("R1", "2.2 k", "SDA pull-up to 1.8 V (DNP if the bus has one)"),
                       ("R2", "2.2 k", "SCL pull-up to 1.8 V (DNP if the bus has one)"),
                       ("R3", "10 k", "MD0 to GND: I2C control"), ("R4", "10 k", "MS/AD to GND: I2C address 0x4A"),
                       ("R5", "33 R", "DOUT series"), ("R6", "10 k", "ALERT# pull-up to 1.8 V")):
    two(ref, what, val, kind="r", desc=f"Resistor {val} 0402")
part("J2", "Microphone input connector, 4 balanced pairs, JST-GH 10",
     [(1, "MIC1+"), (2, "MIC1-"), (3, "MIC2+"), (4, "MIC2-"), (5, "MIC3+"), (6, "MIC3-"),
      (7, "MIC4+"), (8, "MIC4-"), (9, "SHIELD/GND"), (10, "SHIELD/GND")], kind="conn",
     desc="JST-GH 10-pin SMD header (cable to a panel connector on the AI-64 enclosure)")
part("D1", "ESD array for the 8 input lines", [(1, "IO1"), (2, "IO2"), (3, "IO3"), (4, "IO4"),
     (5, "IO5"), (6, "IO6"), (7, "IO7"), (8, "IO8"), (9, "GND")], kind="ic", value="TPD8E003",
     desc="TI TPD8E003 8-ch ESD (or 2 x TPD4E05U06)")
# per channel: AC coupling 1 uF per leg, 1 k series per leg, 8.2 nF across the pair -> ~9.7 kHz
CH = [(1, "3", "1"), (2, "4", "2"), (3, "30", "28"), (4, "29", "27")]   # input, P pin, M pin
for n, pp, pm in CH:
    for leg, adcpin in (("P", pp), ("M", pm)):
        two(f"CA{n}{leg}", f"AC coupling in {n} {leg}", "1 uF", kind="c", desc="Ceramic 1 uF X7R 0603")
        two(f"RA{n}{leg}", f"Anti-alias series in {n} {leg}", "1 k", kind="r", desc="Resistor 1 k 0.1 % 0402")
    two(f"CF{n}", f"Anti-alias across pair {n} (2 x 1 k, 8.2 nF: 9.7 kHz)", "8.2 nF", kind="c",
        desc="C0G 8.2 nF 0603")

# ---- wiring of the M.2 card
for p in ("2", "4", "72", "74"):
    W("+3V3", f"J1.{p}", "C11.1")
W("+3V3", "C11.1", "FB1.1")
W("+3V3", "C11.1", "U2.1")
W("+3V3", "U2.1", "U2.3")
W("+3V3", "U2.1", "C9.1")
W("+3V3", "U2.1", "U1.13")
W("+3V3", "U1.13", "C6.1")
W("+3V3", "U1.13", "C7.1")
W("AVDD", "FB1.2", "U1.8")
W("AVDD", "U1.8", "C1.1")
W("AVDD", "U1.8", "C2.1")
W("+1V8", "U2.5", "U1.14")
W("+1V8", "U2.5", "C10.1")
W("+1V8", "U1.14", "C8.1")
W("+1V8", "U2.5", "R1.1")
W("+1V8", "U2.5", "R2.1")
W("+1V8", "U2.5", "R6.1")
gnds = ["J1.1", "J1.7", "J1.33", "J1.39", "J1.45", "J1.51", "J1.57", "J1.63", "J1.69", "J1.75",
        "U1.7", "U1.12", "U2.2", "C1.2", "C2.2", "C3.2", "C4.2", "C5.2", "C6.2", "C7.2", "C8.2", "C9.2",
        "C10.2", "C11.2", "R3.2", "R4.2", "J2.9", "J2.10", "D1.9"]
for g in gnds[1:]:
    W("GND", gnds[0], g)
W("VREF", "U1.6", "C3.1")
W("LDO_1V8", "U1.11", "C4.1")
W("LDO_1V8", "U1.11", "C5.1")
W("I2S_BCK", "J1.8", "U1.17")
W("I2S_LRCK", "J1.10", "U1.16")
W("I2S_DOUT_ADC", "U1.18", "R5.1")
W("I2S_DOUT", "R5.2", "J1.14")
W("I2C0_SDA", "J1.58", "U1.23")
W("I2C0_SDA", "U1.23", "R1.2")
W("I2C0_SCL", "J1.60", "U1.24")
W("I2C0_SCL", "U1.24", "R2.2")
W("ADC_INT", "U1.21", "J1.62")
W("ADC_INT", "J1.62", "R6.2")
W("MD0", "U1.26", "R3.1")
W("MS_AD", "U1.25", "R4.1")
for n, pp, pm in CH:
    jp, jm = 2 * n - 1, 2 * n
    for leg, jpin, adcpin, dio in (("P", jp, pp, 2 * n - 1), ("M", jm, pm, 2 * n)):
        W(f"MIC{n}{leg}_IN", f"J2.{jpin}", f"CA{n}{leg}.1")
        W(f"MIC{n}{leg}_IN", f"J2.{jpin}", f"D1.{dio}")
        W(f"MIC{n}{leg}_AC", f"CA{n}{leg}.2", f"RA{n}{leg}.1")
        W(f"ADC{n}{leg}", f"RA{n}{leg}.2", f"U1.{adcpin}")
    W(f"ADC{n}P", f"U1.{pp}", f"CF{n}.1")
    W(f"ADC{n}M", f"U1.{pm}", f"CF{n}.2")

# =========================================================================== microphone board
part("JM1", "Mic board connector: 12 V pair + mic pair",
     [(1, "+12V"), (2, "0V"), (3, "MIC+"), (4, "MIC-")], kind="conn", where="mic",
     desc="4-pin header / screw terminal on the mic board")
part("UM1", "12 V -> 3.3 V LDO (16 V max in)", [(1, "GND"), (2, "OUT"), (3, "IN")], kind="ic",
     value="MCP1703A-3302", where="mic", desc="Microchip MCP1703A-3302E/CB, SOT-23")
part("MK1", "Analog MEMS microphone, differential output", [(1, "OUT+"), (2, "OUT-"), (3, "VDD"),
     (4, "GND")], kind="ic", value="ICS-40730", where="mic",
     desc="TDK ICS-40730 (VERIFY land pattern / pin numbers against its datasheet)")
part("UM2", "Dual rail-to-rail op-amp, two unity buffers (balanced line driver)",
     [(1, "OUTA"), (2, "INA-"), (3, "INA+"), (4, "V-"), (5, "INB+"), (6, "INB-"), (7, "OUTB"),
      (8, "V+")], kind="ic", value="OPA2322", where="mic", desc="TI OPA2322AIDGK, 1.8-5.5 V, SOIC/VSSOP-8")
two("FBM1", "12 V input ferrite", "600R@100MHz", kind="r", where="mic", desc="Ferrite bead 0603")
for ref, val, what in (("CM1", "10 uF", "12 V in (25 V)"), ("CM2", "1 uF", "3.3 V out"),
                       ("CM3", "100 nF", "MK1 VDD"), ("CM4", "100 nF", "UM2 supply")):
    two(ref, what, val, kind="c", where="mic", desc=f"Ceramic {val}")
two("RM1", "Build-out MIC+", "100 R", kind="r", where="mic", desc="Resistor 100 R 0402")
two("RM2", "Build-out MIC-", "100 R", kind="r", where="mic", desc="Resistor 100 R 0402")

W("M12V", "JM1.1", "FBM1.1")
W("M12V_F", "FBM1.2", "UM1.3")
W("M12V_F", "UM1.3", "CM1.1")
W("M3V3", "UM1.2", "CM2.1")
W("M3V3", "UM1.2", "MK1.3")
W("M3V3", "MK1.3", "CM3.1")
W("M3V3", "UM1.2", "UM2.8")
W("M3V3", "UM2.8", "CM4.1")
mg = ["JM1.2", "UM1.1", "CM1.2", "CM2.2", "CM3.2", "CM4.2", "MK1.4", "UM2.4"]
for g in mg[1:]:
    W("M0V", mg[0], g)
W("MK_P", "MK1.1", "UM2.3")
W("MK_M", "MK1.2", "UM2.5")
W("BUF_A", "UM2.1", "UM2.2")
W("BUF_A", "UM2.1", "RM1.1")
W("BUF_B", "UM2.7", "UM2.6")
W("BUF_B", "UM2.7", "RM2.1")
W("MIC_P", "RM1.2", "JM1.3")
W("MIC_M", "RM2.2", "JM1.4")

if __name__ == "__main__":
    for k, v in sorted(nets().items()):
        print(f"{k:14s} {' '.join(v)}")
    print("unconnected:", unconnected())
    print(len(PARTS), "parts,", len(WIRES), "wires,", len(nets()), "nets")
