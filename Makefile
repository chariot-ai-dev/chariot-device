PY = .venv/bin/python
all: docs wiring kicad cape cards
docs:   ; $(PY) hw/gen_docs.py
wiring: ; $(PY) hw/gen_wireviz.py
kicad:  ; $(PY) hw/gen_kicad.py && $(PY) hw/check_kicad.py
cape:   ; $(PY) hw/gen_cape.py
cards:  ; $(PY) hw/gen_cards.py
.PHONY: all docs wiring kicad cape cards
