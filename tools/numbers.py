#!/usr/bin/env python3
"""numbers.py: geometry/chair-numbers.yaml -> chair/numbers.hh (kept in chariot-contracts).
    tools/numbers.py OUT.hh          writes it
    tools/numbers.py --check OUT.hh  fails when OUT.hh is not what the table says"""
import hashlib
import sys
from pathlib import Path

import yaml

SRC = Path(__file__).resolve().parent.parent / "geometry" / "chair-numbers.yaml"
STATUS = ("owner", "measured", "derived", "assumed", "proposal")


def text():
    raw = SRC.read_bytes()
    d = yaml.safe_load(raw)
    out = ["// WRITTEN by chariot-device tools/numbers.py from geometry/chair-numbers.yaml. Do not edit: change the table.",
           "// Metres, seconds, radians. No program keeps its own value of any of these.", "#pragma once", "", "namespace chair::num {",
           "constexpr int kVersion = %d;" % d["version"],
           'constexpr const char* kSource = "%s";' % hashlib.sha256(raw).hexdigest()[:16]]
    for name, n in d["numbers"].items():
        assert set(n) == {"value", "status", "what"} and n["status"] in STATUS and isinstance(n["value"], float), name
        out.append("constexpr double %-17s = %-6s // %s: %s" % (name, "%s;" % n["value"], n["status"], n["what"]))
    return "\n".join(out + ["}  // namespace chair::num", ""])


if __name__ == "__main__":
    a = sys.argv[1:]
    if len(a) == 2 and a[0] == "--check":
        sys.exit(0 if Path(a[1]).read_text() == text() else "%s is not what the table says: run tools/numbers.py %s" % (a[1], a[1]))
    if len(a) != 1:
        sys.exit(__doc__)
    Path(a[0]).write_text(text())
