# Joystick frame spec v1 (FROZEN 2026-11-19; R5F_STATUS bits 4-5 added with opus the same day)

Link: ESP32-C3 UART1 (GPIO7 TX, GPIO6 RX) <-> AI-64 main_uart1 owned by the R5F
(P8_17 RX, P8_18 TX). 115200 baud, 8N1, no flow control. All multi-byte fields little-endian.
Implementations: chariot-firmware [`joystick/`](https://github.com/chariot-ai-dev/chariot-firmware/tree/main/joystick) (ESP32-C3, codec in
`joystick/logic/joy_frame.c`) and the R5F motor layer (opus). A change to anything here bumps the version byte in the frame type.

## Framing (both directions)

| Offset | Size | Field | Value |
|---|---|---|---|
| 0 | 1 | SYNC0 | 0xA5 |
| 1 | 1 | SYNC1 | 0x5A |
| 2 | 1 | TYPE | see below |
| 3 | 1 | LEN | payload length in bytes |
| 4 | LEN | PAYLOAD | |
| 4+LEN | 2 | CRC | CRC-16/CCITT-FALSE (poly 0x1021, init 0xFFFF, no reflection, xorout 0) over TYPE, LEN and PAYLOAD |

Receiver: hunt for A5 5A, read TYPE and LEN (LEN > 32: resync), read payload + CRC, drop the
frame on a CRC error and resync from the byte after the A5. Unknown TYPE with a good CRC: ignore.
Keep the bytes that follow a good frame (they may already hold the next one); a false start
with a plausible LEN then delays a real frame by at most one frame period.
Check value: CRC over the ASCII bytes "123456789" = 0x29B1.

## TYPE 0x01 JOY_STATE: ESP32 -> R5F, every 10 ms (100 Hz), LEN = 14

| Offset in payload | Size | Field | Meaning |
|---|---|---|---|
| 0 | u8 | seq | +1 per frame, wraps 255 -> 0 |
| 1 | u8 | flags | bit 0 GRIP (ESP32 sees the grip enable closed), bit 1 ARMED (zero valid, calibrated, no fault), bit 2 FAULT, bit 3 CALIBRATED, bit 4 ZEROING, bit 5 MODE_REJECTED (a button press was refused, held 1 s), bit 6 OVERLOAD (force beyond the clamp), bit 7 reserved 0 |
| 2 | u8 | mode | 0 FORWARD, 1 BACK, 2 PIVOT |
| 3 | u8 | fault | 0 none, 1 SAT_A, 2 SAT_B, 3 STALE_A, 4 STALE_B, 5 NOISE_A, 6 NOISE_B (implausible signal: jumps no hand can make, or a frozen value), 7 ZERO_RANGE, 8 NO_CAL, 9 BOOT (not armed yet) ; the first fault since the last re-arm |
| 4 | i16 | fx | forward force, 0.01 N, + = pushed forward (diagnostic) |
| 6 | i16 | fy | sideways force, 0.01 N, + = pushed right (diagnostic) |
| 8 | i16 | throttle | -1000 .. +1000, deadband, shaping and mode already applied |
| 10 | i16 | steering | -1000 .. +1000, + = turn right |
| 12 | u8 | age | ms since the newer of the two HX711 samples used (0-255, 255 = 255 or more) |
| 13 | u8 | reserved | 0 |

Frame length on the wire: 20 bytes (17 % of the link at 100 Hz).

Guarantees from the ESP32: throttle = steering = 0 whenever GRIP = 0, ARMED = 0 or FAULT = 1.
In FORWARD throttle >= 0, in BACK throttle <= 0 (and >= -300 by default), in PIVOT throttle = 0.

## TYPE 0x81 R5F_STATUS: R5F -> ESP32, every 250 ms, LEN = 4

| Offset | Size | Field | Meaning |
|---|---|---|---|
| 0 | u8 | last_seq | seq of the last JOY_STATE the R5F accepted |
| 1 | u8 | state | bit 0 JOYSTICK_ACTIVE (selected as the drive source), bit 1 ESTOP_OPEN, bit 2 HOLD, bit 3 OVERVOLT (bus > 27.4 V), bit 4 NEED_NEUTRAL (grip held, the R5F waits for 300 ms neutral before MANUAL), bit 5 REMOTE_STOP (a HOLD / DISARM / e-stop from ELRS, a GCS or Linux is latched: release, neutral, re-grip to drive again), bits 6-7 reserved 0 |
| 2 | u8 | reserved | 0 |
| 3 | u8 | reserved | 0 |

Informational only (mode LED colour, console). The ESP32 must work identically without it.

## Rules on the R5F side (normative)

1. A JOY_STATE is FRESH if its CRC is good, it arrived less than 100 ms ago, and its seq
   differs from the previous accepted one by 1 to 5 (mod 256). A repeated seq (stuck sender)
   or a jump greater than 5 is not fresh (the next frame re-synchronises the count).
2. The joystick may drive only while ALL of: the latest frame is fresh, flags.GRIP = 1,
   flags.ARMED = 1, flags.FAULT = 0, and the hard-wired JOY_ENABLE pin (P8_26) reads high.
3. Otherwise the joystick contributes throttle = steering = 0; if it was the active source,
   the vehicle goes to HOLD (brakes per the motor layer) and does not resume another source by
   itself.
4. Priority: hardware e-stop > joystick (rule 2 true) > ELRS > autonomy.
5. throttle / steering map to ArduRover MANUAL inputs -1..+1 (divide by 1000); the motor
   layer keeps its own slew and current limits.

## Timing

HX711 at 80 SPS: a new sample every 12.5 ms; frames carry the newest sample (age tells how
old). The ESP32 declares STALE when a channel has produced no sample for 30 ms.
