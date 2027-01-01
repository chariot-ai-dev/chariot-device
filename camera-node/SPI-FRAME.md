# Camera node SPI frame spec v1 (DRAFT, parked until hardware in the loop stands)

A **camera node** is an ESP32-C3 mounted beside each of the four cameras. It has an IMU (LSM6DS3), a microphone and lamps.
**The camera itself is a separate Ethernet camera and is not connected to the node**; they share the bracket and the 12 V.

Link: SPI7 of the AI-64, owned by **Linux** (master) <-> the four nodes (slaves). The R5F has no part in it.
Linux side: [LINUX.md](LINUX.md). Code: chariot-firmware [`camera-node/`](https://github.com/chariot-ai-dev/chariot-firmware/tree/main/camera-node)
(codec, lamp logic, host tests). **Nothing is wired; there is no ESP program and no Linux program yet.** Numbers marked * are estimates.

## Transfer

| | |
|---|---|
| Mode, clock | SPI mode 3, MSB first, 4 MHz. Faster only after a measurement on the real cable |
| Length | always 512 bytes, both directions at once: 1.02 ms |
| Rate | 100 Hz per node, a fixed schedule, one node after the other: the bus is busy 41 % of the time |
| Catching up | while a node reports `audio_left` > 160, Linux reads it again in the same round |
| Byte order | little-endian |
| CRC | CRC-16/CCITT-FALSE as the joystick (poly 0x1021, init 0xFFFF, no reflection, xorout 0) over bytes 0 to 509, at 510. Check value: "123456789" = 0x29B1 |

Why 512 at 100 Hz: 10 ms are 160 audio samples and 4.2 IMU samples; the frame holds 192 and 6, and DMA needs at least 160 bytes.
The node prepares its answer before the transfer, so what it says about DOWN frame n comes with frame n+1 or later, and data are 10 to 20 ms old.

The node keeps **200 ms** of audio (6.4 kB) and IMU samples. If Linux is 50 ms late, about five quick rounds (20 ms) catch up. When the
buffer is full the oldest samples go, and the running numbers show the gap.

## Header, both directions

| Offset | Size | Field | Value |
|---|---|---|---|
| 0 | u8 | magic | 0xC4 |
| 1 | u8 | version | 0x01 |
| 2 | u8 | type | 0x01 DOWN, 0x81 UP |
| 3 | u8 | node | 0 front left, 1 front right, 2 rear left, 3 rear right (the chair's own left and right); 0xFF: no id stored |
| 4 | u8 | seq | +1 per frame, wraps; each direction and node counts for itself |
| 5 | u8 | ack | seq of the last good frame from the other side |

## DOWN 0x01: Linux -> node

| Offset | Size | Field | Meaning |
|---|---|---|---|
| 6 | u8 | lamps | bit 0 left, 1 right, 2 stop, 4 tail, 5 back; 3 free. The same for all nodes; each lights what it has |
| 7 | u8 | brightness | 255 full. Not for the stop lamp. The node raises it to 26: a lamp that is asked for is never dark |
| 8 | u16 | period_ms | blink period, 400 to 2000 (never above 2.5 Hz) |
| 10 | u16 | on_ms | lit while phase < on_ms; at least 100 on and 100 off |
| 12 | u16 | phase_ms | phase **at this chip select**, below period_ms: computed new for every frame and node |
| 14 | 496 | reserved | sent 0, ignored |

## UP 0x81: node -> Linux

| Offset | Size | Field | Meaning |
|---|---|---|---|
| 6 | u8 | flags | bit 0 linked, 1 fail-safe, 2 rx_us valid, 3 temperature valid |
| 7 | u8 | boot | random number drawn at each start: a change = the node was reset |
| 8 | u16 | faults | bit 0 no id, 1 IMU absent, 2 IMU samples lost, 3 microphone, 4 audio lost, 5 hot, 6 last reset by brownout, 7 by watchdog, 8 bad DOWN frames since the last UP |
| 10 | u8 | lamps | lit at this moment, bits as in DOWN |
| 11 | u8 | rx_seq | the DOWN frame that `rx_us` belongs to |
| 12 | u32 | t_us | node clock when the frame was built |
| 16 | u32 | rx_us | node clock at the **falling edge of chip select** of that frame |
| 20 | i16 | temp | IMU temperature, 0.01 degC |
| 22 | u8, u8 | imu_n, imu_type | 0 to 6 samples; 1 LSM6DS3, 2 LSM6DS3TR-C |
| 24 | u32 | imu_t_us | node clock at the first IMU sample |
| 28 | u16 | imu_index | running number of that sample; a gap = samples lost |
| 30 | u16 | imu_period | measured, 0.1 us (416 Hz: about 24038) |
| 32 | u32 | audio_index | running number of the first audio sample; a gap = samples lost |
| 36 | u32 | audio_t_us | node clock at that sample |
| 40 | u16, u16 | audio_n, audio_left | 0 to 192 samples here; how many still wait |
| 44 | 4 | reserved | sent 0, ignored |
| 48 | 6 x 12 | IMU | gyro x y z, accel x y z, i16 raw counts in the chip's axes, +-2000 dps, +-16 g, 416 Hz |
| 120 | 192 x 2 | audio | i16, 16 kHz by the node's own clock |
| 504 | 6 | reserved | sent 0, ignored |

## What is valid

| Seen | Meaning | Do |
|---|---|---|
| all 0x00 or all 0xFF | no node, no power, or not ready | no data |
| other magic, version, type or node; bad CRC | disturbed, cut off, wrong plug or wrong id | drop the whole frame; count it by reason |
| good CRC, same seq | the slave had nothing new and sent old bytes, or a stuck sender | not fresh |
| seq 1 to 5 further | fresh | use it |
| any other seq | restart or long gap | not fresh; the next frame counts again |

After a start the first good frame only sets the count, so a link needs two. Linux: no fresh frame for 100 ms = node absent (clear its bit in
`SignalState.outputs`), go on sending. After a change of `boot`, begin the clock fit of that node anew.

## Time

There is no interrupt wire. The falling chip select is the one moment both sides see:

* the node stamps it in an interrupt (`rx_us`);
* Linux sets the chip select itself and reads CLOCK_MONOTONIC just before and just after, so it knows a **window** that holds the edge.

For each node Linux fits a line (offset and rate) over the last 5 s: 500 pairs, keep the 30 % with the narrowest windows, drop
outliers, fit, repeat. Being late only widens a window, and that pair is then left out. IMU and audio stamps go through the same line.
Microphone clock and microsecond counter of a node run from one crystal, so one line serves both.

| Error | Estimate * | Why |
|---|---|---|
| between two nodes | 1 to 3 us, 10 us as the limit (3.4 mm of sound) | delays that all nodes share cancel. A simulation with assumed delays gives 0.6 us rms, 2.3 us at worst |
| node against Linux | 5 to 20 us | half a window plus the node's shortest interrupt delay; constant |
| IMU against a camera picture | **milliseconds, until calibrated** | not this link: when the Ethernet camera exposes is not known, and the IMU's own filter delays by about a millisecond. Turn the chair, compare the turn in pictures and gyro, and store the offset |

To be measured: the widths of the windows, the node's interrupt delay with flash and I2S busy, and the rate over a warm-up.

## Lamps (12 V LED strips), and no link

| Node | Lamps |
|---|---|
| front left / right | its blinker |
| rear left / right | its blinker, tail and stop (one red strip: tail a fifth, stop full), reversing light |

| State of the node | Lamps |
|---|---|
| after a start, before the first fresh frame | all off |
| linked | as asked |
| **no fresh frame for 300 ms** | **its blinker (so both sides of the chair) and tail on, the rest off** |

* Without a link each node keeps the last blink schedule, so they stay in step (crystals of +-40 ppm: 5 ms apart after a minute).
* The stop lamp comes from Linux only. **With Linux dead and the chair driven by hand it blinks on both sides, but shows no braking.**
* Linux: if the signal service is silent for 1 s, send both blinkers and tail. The bus process must not repeat old wishes.

## Cable and buffers

Each camera position gets two Ethernet cables: one for the camera (network and 12 V; a converter there makes 5 V for the node), and one
**only for SPI**, a pair for each signal with its ground: SCK, MOSI, MISO, CS.

**Danger: the two look the same. 12 V from the camera cable in an SPI socket destroys the AI-64.** Use another connector for SPI at the cape, or
at least another colour and a key.

| Signal | Header | Ball, pad, mode | Second ball, off |
|---|---|---|---|
| clock | P9_31 | U3, 0x234, SPI7_CLK (6) | AB26 0xD4 |
| MOSI | P9_30 | V6, 0x238, SPI7_D0 (6), **BOOTMODE4** | AE28 0xB4 |
| MISO | P9_29 | V5, 0x23C, SPI7_D1 (6), **BOOTMODE5** | AB25 0xD8 |
| CS front left | P9_28 | U2, 0x230, GPIO1_11 (7) | AF28 0xB0 |
| CS front right | P9_23 | AG20, 0x28, GPIO0_10 (7) | |
| CS rear left | P8_21 | AF21, 0x7C, GPIO0_30 (7) | |
| CS rear right | P8_22 | AH23, 0x14, GPIO0_5 (7) | |

Nothing may pull or drive P9_29 and P9_30 while the AI-64 starts. So, on the cape (all powered by the AI-64's 3.3 V):

* clock, MOSI and CS go out through buffers, one output per node, 47 R in series; the header pins see only buffer inputs;
* **MISO comes back through one three-state buffer per node, such as an SN74LVC125A, enabled by that node's CS.** All CS have 10 k pull-ups, so in reset
  every one is off. An unpowered or hung node cannot block the others; 10 k pull-up on each node's MISO line.

On the node: clock, MOSI and CS enter through a buffer with Ioff, such as SN74LVC3G34, powered by the node, so that no current flows into an unpowered
ESP; 10 k pull-up on CS; 47 R in the MISO output. At 4 MHz half a clock is 125 ns; 2 m of cable there and back and the buffers take about 35.

## Pins of a small C3 board (13 pins: 0 to 10, 20, 21)

| GPIO | Use | Note |
|---|---|---|
| 6, 7, 2, 10 | SPI clock, MOSI, MISO, CS | the chip's direct pins. **2 is a strap: 10 k pull-up.** The CS edge interrupt is on 10 |
| 8, 9 | I2C SDA, SCL: IMU, 400 kHz | **straps, must be high: the I2C pull-ups do that.** 9 is also the BOOT button |
| 0 | IMU INT1 | stamps the IMU samples |
| 21, 20, 1 | I2S bit clock, word clock, microphone data | 21 sends boot text after a reset: harmless |
| 3, 4, 5 | MOSFET gates: blinker, red, reversing light | no straps; **10 k pull-down: off in reset.** PWM at 20 kHz, so that camera pictures show no stripes |
| 18, 19 | USB | stay free for flashing and the console |

It fits; a rear node has none left, a front node two. **The id** is therefore stored in flash, written once over USB. Linux knows from the chip select
who must answer, so a swapped plug or a wrong id is found and the node stays dark. Look once after every assembly.

## What this changes

| Today | With this |
|---|---|
| pin table, [DESIGN.md](../docs/DESIGN.md) section 6: bare LSM6DS3 at the front cameras on SPI6, read by the R5F at 833 Hz | on all four nodes, 416 Hz, read by Linux. SPI6 keeps the cape IMU only; the camera-IMU reader in the R5F image goes, and P9_11 and P9_13 get free |
| P9_29 and P9_30 are on the list of forbidden pins | used, with the buffers above. `hw/pins.py` is **not** changed yet |
| horn and chime | not on the node: one switched or PWM output of the R5F; pin and device open |
| 12 V supply, 3 A: cameras and fan | LED strips and nodes come on top: add it up again |

### Alternative: microphones straight on the AI-64

Four I2S microphones on the AI-64's audio port McASP9 (P8_31 bit clock, P8_05 word clock, P8_06 and P8_25 data, two microphones each) would share one
clock and need no fit: plain ALSA with DMA. It needs a third cable to every camera. Two traps in the kernel code: the card needs `system-clock-direction-out`, otherwise
McASP waits for an outside clock; and the channels come out as front left, rear left, front right, rear right. An M.2 card with a PCM1865 and analog microphones also has one clock, but
is a board of its own. Take one of them if the fit does not reach 10 us.

## Open questions for the owner

| # | Question | Recommendation |
|---|---|---|
| 1 | No stop lamp while Linux is dead: acceptable? | yes for tests; for the road, lead one wire from the R5F to the rear strips |
| 2 | Which connector for SPI at the cape? | not RJ45 |
| 3 | Speech now leaves the node. May it be recorded? | no by default: from the bus process to ODAS only |

## Sources

Pins: BeagleBoard-DeviceTrees `bbai64-pins.txt`. [ESP32-C3 datasheet](https://documentation.espressif.com/esp32-c3_datasheet_en.pdf) v2.5, tables 2-1, 3-1, 3-3.
[ESP-IDF, SPI slave](https://docs.espressif.com/projects/esp-idf/en/stable/esp32c3/api-reference/peripherals/spi_slave.html).
[LSM6DS3 datasheet](https://docs.arduino.cc/resources/datasheets/LSM6DS3-datasheet.pdf). TI [SN74LVC3G34](https://www.ti.com/product/SN74LVC3G34) (Ioff).
Not checked: the SN74LVC125A without power, the ESP's output delay as a slave (Espressif gives none).
