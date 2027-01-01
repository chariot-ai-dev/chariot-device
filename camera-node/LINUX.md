# Camera nodes: the Linux side (DRAFT, parked)

Nothing here has run on a board. Frame, pins and time: [SPI-FRAME.md](SPI-FRAME.md). The cameras are separate Ethernet cameras and not part of this.
Kernel facts are from the source of TI's 6.12.57.

## The way of the data

| Wire | Kernel driver | Device | Process | Consumer |
|---|---|---|---|---|
| SPI7 clock, MOSI, MISO | `spi-omap2-mcspi`, `spidev` | `/dev/spidev*.0` | `CamNodes` | below |
| four chip selects | `gpio-davinci`, GPIO character device | two gpiochips: gpio0 (10, 30, 5), gpio1 (11) | `CamNodes` | the nodes |

`CamNodes` alone owns the bus. Each message carries the node, `boot`, and host time (CLOCK_MONOTONIC) from the fitted line:

| Message | Needs | Goes to |
|---|---|---|
| IMU | time of the first sample, period, running number, raw samples, scale, temperature, estimated time error | image compensation in perception |
| node state | present, faults, lamps lit, last frame, rate in ppm, bad frames by reason | the signal service (`outputs`) |
| audio | running number, time of the first sample, rate, 16-bit samples, gaps | the resampler, then ODAS |

The messages are not in the contracts yet. Lamp wishes come from `SignalState`.

**No kernel module of our own.** Sample numbers and node stamps carry the time, so it does not matter when Linux wakes up, as long as it is less than 200 ms late.

## Why the process sets the chip selects

All nodes use SPI channel 0, and `CamNodes` sets the chip selects as GPIO lines around each transfer. Two reasons:

1. **DMA.** The kernel driver takes the DMA channel by the number of the chip select. Its table for SPI7 knows channels 0 and 1; the entries for 2 and 3 look
   mistyped (0x4630 and 0x463a where 0x462a and 0x462b should be), so two nodes would go without. This way all four use channel 0.
2. **Time.** The clock is read just before and after the edge. Inside a SPI call the edge could be anywhere.

Price: two more system calls per transfer, and the process must set all lines high at start and end. If that is not good enough: `cs-gpios` in the
device tree and a fix of the kernel table, same wiring. The kernel's `spi-mux` would need a decoder chip, and is off in the kernel configuration I read.

## Load at 4 MHz, 4 nodes x 100 Hz x 512 bytes

| | Bus | One A72 core (of two) |
|---|---|---|
| without DMA: the driver waits for every byte | 41 % | 41 % at least, about 50 % * |
| with DMA (from 160 bytes up) | 41 % | about 2 to 4 % * |

Start without DMA, but it is no state to stay in. The waiting is in the process and can be interrupted. * estimates.

## Audio to ODAS

1. Resample each node's 16 kHz to one common 16 kHz in CLOCK_MONOTONIC with the fitted line (40 ppm = 0.64 samples a second). 10 us are 3.4 mm of sound, a sample is 2.1 cm.
2. Hold all channels back by a fixed 40 ms, then write four channels together. A gap becomes silence, never a shift.
3. Hop n of ODAS (it counts from 1) begins at t0 + (n - 1) x 8 ms: that gives its results a host time.

| Way into ODAS | |
|---|---|
| **TCP socket on the same machine (recommended)** | ODAS reads whole hops and waits, so it has no clock of its own. Our ODAS setup already uses it. Start the resampler first: ODAS connects once and gives up |
| named pipe as `file` | works too: it reads whole hops |
| sound card through `snd-aloop` | no: one more clock that drifts, and ODAS stops at the first overrun |

ODAS: `fS = 16000; hopSize = 128; nBits = 16; nChannels = 4`, `map: (1, 2, 3, 4)` = front left, front right, rear left, rear right. Microphone positions: `cameras` in
[chair-geometry.yaml](../geometry/chair-geometry.yaml). Those are mount points; the microphones' own offsets must be measured.

**What to expect:** the microphones are 0.42 to 0.69 m apart (up to 2 ms of sound). That is good for the direction of a voice or a horn. For clean
speech by beamforming it is poor: above 250 to 400 Hz the directions become ambiguous.

## Device tree

[`dt/k3-j721e-ai64-camera-nodes.dtso`](dt/k3-j721e-ai64-camera-nodes.dtso): SPI7, pins, one `spidev`. DMA is in it as a comment. It compiles and applies to TI's
base tree for the board, with and without DMA, also after the R5F's bench overlay; no other node of the base tree uses these pads. Before it is used:

* **U-Boot takes three overlays and all three places are in use.** Merge the source into the R5F overlay.
* That overlay keeps GPIO0 lines 1, 2, 10 and 30 for the R5F. This one gives them back to Linux.
* **The R5F image must be built without its camera-IMU reader**, or both drive P9_23 and P8_21.

## First steps on the board

Keep the old boot entry. Undo for every step: start the old entry, unplug the cape.

| # | Do | Expect |
|---|---|---|
| 1 | read only: `modinfo spidev spi-omap2-mcspi`; `gpioinfo`; which R5F image runs | modules there; lines named and free |
| 2 | boot the cape with buffers, nodes off, then on, then held in reset | the AI-64 starts as always (BOOTMODE4 and 5) |
| 3 | boot with the overlay | `/dev/spidev*.0`; nothing new in `dmesg` but SPI7 |
| 4 | **after boot** join P9_30 and P9_29, send 512 bytes; **take the wire out before any reset** (both are boot pins) | the same bytes back; about 1.0 to 1.3 ms |
| 5 | set a chip select 10000 times, read the clock before and after | most windows below 10 us; note the distribution under load |
| 6 | DMA: take the comment away, repeat 4 | the same bytes, little CPU; no "No configuration for psi-l thread" in `dmesg` |
| 7 | one node, then four, on the real cable, 1 h at 4 MHz | no CRC errors; raise the clock until they come, then halve it |
| 8 | one source to two chip selects at once, or two nodes' microphones side by side and a click | less than 10 us between nodes, also after a restart and while warming up |
| 9 | turn the chair, compare pictures and gyro | one constant offset for each camera: store it |
