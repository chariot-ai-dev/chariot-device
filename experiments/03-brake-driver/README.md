# 03: brake driver (high-side P-MOSFET)

Proves one brake channel of the cape: Q4 2N3904 + Q1 IRF9540N + R4, R24, R26 + flyback diode D3.
The brakes hold when unpowered; the switch powers the coil to RELEASE it. The gate swing is half
of VBRK (6 V at 12 V, 14.6 V at 29.2 V), inside the MOSFET's 20 V limit.

## Parts

Q1 (from the "IRF9540N" bag: read the marking, M11), Q4 2N3904, R4 + R24 + R26 10 k, D3 UF4007,
Uno, 12 V bench supply with a 1 A limit. Load: a 12 V relay coil or a 12 V lamp first (an
inductive load shows the flyback diode working); the real 24 V brake coil afterwards, with the
supply at 24 V and a limit of 24 V / R_coil + 20 % (M8). Optional readback: 2 x 56 k + 2 x 10 k.

## Wiring

| From | To | Note |
|---|---|---|
| Uno D8 | R4 10 k -> Q4 base (middle leg of a 2N3904, flat face towards you: E B C) | |
| Q4 emitter | GND | |
| Q4 collector | R26 10 k -> node GATE | |
| node GATE | Q1 gate (left leg, TO-220 tab away from you: G D S); R24 10 k to VBRK | |
| Q1 source (right leg) | VBRK = supply + | |
| Q1 drain (middle leg / tab) | BRK_SW: load +, D3 cathode (band) | the tab is the drain: keep it off other metal |
| load - | GND | |
| D3 anode | GND | |
| Supply - | GND and Uno GND | common negative |
| Optional: BRK_SW -> 56 k -> A2 -> 10 k -> GND; VBRK -> 56 k -> A3 -> 10 k -> GND | | readback up to 33 V |

## Procedure

1. Supply off, D8 low. Measure Q1 gate-to-source with a meter while you switch on: 0 V.
2. `r`: load on; gate-source about -6 V at 12 V. `a`: off; 0 V.
3. `c 20`: 20 release/apply cycles; Q1 stays cold, no spikes above VBRK + 1 V on the drain (scope)
   thanks to D3.
4. Pull the Uno USB while released: the load must drop (R4 floats, R24 turns Q1 off).
5. With the real brake coil at 24 V: `r` the shaft turns freely, `a` it locks; measure the coil
   current.

## Pass

Load follows the command; release drop (VBRK - BRK_SW) below 0.3 V at the brake current; brake
applies when the Uno loses power; Q1 not warm after 1 minute released.

## Measured

| Item | Value |
|---|---|
| M11: marking on Q1 | |
| M8: brake coil resistance / current at 24 V | |
| Drop VBRK - BRK_SW, released | |
