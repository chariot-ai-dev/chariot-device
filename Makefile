PY = .venv/bin/python
all: docs wiring kicad cape cards
docs:   ; $(PY) hw/gen_docs.py
wiring: ; $(PY) hw/gen_wireviz.py
kicad:  ; $(PY) hw/gen_kicad.py && $(PY) hw/check_kicad.py
cape:   ; $(PY) hw/gen_cape.py
cards:  ; $(PY) hw/gen_cards.py
pcb:    ; /usr/bin/python3 hw/gen_pcb.py    # KiCad's own python (pcbnew), not the venv
.PHONY: all docs wiring kicad cape cards pcb

# breadboard experiments: compile only (arduino-cli with the arduino:avr and esp32:esp32 cores)
UNO = arduino:avr:uno
C3  = esp32:esp32:esp32c3:CDCOnBoot=cdc
ACLI = arduino-cli compile --warnings default --build-path /tmp/wc-exp-build
experiments:
	for e in 01-motor-bts7960 02-gated-drive 03-brake-driver 04-estop-vbat 05-imu-i2c 07-loadcell-hx711 08-gps-uart; do \
	  rm -rf /tmp/wc-exp-build; $(ACLI) -b $(UNO) experiments/$$e >/dev/null && echo "uno  $$e ok" || exit 1; done
	for e in 06-imu-spi-lsm6ds3 07-loadcell-hx711 08-gps-uart; do \
	  rm -rf /tmp/wc-exp-build; $(ACLI) -b $(C3) experiments/$$e >/dev/null && echo "c3   $$e ok" || exit 1; done
.PHONY: experiments
