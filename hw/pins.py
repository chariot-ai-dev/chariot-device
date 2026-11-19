"""AI-64 pin allocation: the single source for docs/pin-allocation.md, the wiring
diagrams and the schematic.

Sources (checked 2026-11-19):
  * BeagleBoard-DeviceTrees v6.12.x-Beagle  pinmux/board/bbai64/bbai64-pins.txt
    (header pin -> ball -> mux modes -> padconfig offset)
  * kevinacahalan/BeagleBoneAI64_Heterogeneous_App_Example custom_overlays/
  * TDA4VM datasheet SPRSP36L, table 5-1 (pin attributes: reset state, bootmode)

A header pin that carries two SoC balls is written P9_25 with ball_off = the
ball that must stay disabled (hi-Z, receiver off, no pull).
"""
from dataclasses import dataclass

MAIN_PMX = 0x0011C000   # CTRLMMR padconfig base, MAIN domain (J721E_IOPAD)
WKUP_PMX = 0x4301C000   # CTRLMMR padconfig base, WKUP/MCU domain


@dataclass
class Pin:
    signal: str        # net name used in the diagrams and the schematic
    header: str        # P8_19
    ball: str          # active SoC ball
    func: str          # mux function on that ball
    mode: int          # mux mode
    pad: int           # padconfig offset (MAIN unless domain == 'WKUP')
    owner: str         # core / OS that drives it
    direction: str     # out / in / analog
    level: str
    group: str
    note: str = ""
    ball_off: str = ""     # second ball on the same header pin: keep disabled
    pad_off: int = -1
    domain: str = "MAIN"
    status: str = "agreed"  # agreed = opus agreed on s-a8331e18; fixed = in the board files before; proposed = pending

    @property
    def num(self):
        return int(self.header.split("_")[1])

    @property
    def hdr(self):
        return self.header.split("_")[0]


Z = "Zephyr R5F (main_r5f1_0)"

PINS = [
    # ---- motor drive: 4 x eHRPWM ------------------------------------------------
    Pin("PWM_L_FWD", "P8_19", "V29", "EHRPWM0_A", 6, 0x164, Z, "out", "3.3 V", "motor",
        "left BTS7960 RPWM through U1"),
    Pin("PWM_L_REV", "P8_13", "V27", "EHRPWM0_B", 6, 0x168, Z, "out", "3.3 V", "motor",
        "left BTS7960 LPWM through U1"),
    Pin("PWM_R_FWD", "P9_25", "W26", "EHRPWM4_B", 6, 0x1A4, Z, "out", "3.3 V", "motor",
        "right BTS7960 RPWM through U1", ball_off="AC4", pad_off=0x200),
    Pin("PWM_R_REV", "P8_37", "Y27", "EHRPWM5_A", 6, 0x1AC, Z, "out", "3.3 V", "motor",
        "right BTS7960 LPWM through U1", ball_off="AD21", pad_off=0x2C),
    # ---- motor / brake GPIO -----------------------------------------------------
    Pin("EN_L", "P8_07", "AD24", "GPIO0_15", 7, 0x3C, Z, "out", "3.3 V", "motor",
        "left BTS7960 R_EN + L_EN (tied) through U1; high = bridge on"),
    Pin("EN_R", "P8_08", "AG24", "GPIO0_14", 7, 0x38, Z, "out", "3.3 V", "motor",
        "right BTS7960 R_EN + L_EN (tied) through U1; high = bridge on"),
    Pin("BRAKE_L", "P8_09", "AE24", "GPIO0_17", 7, 0x44, Z, "out", "3.3 V", "brake",
        "high = left brake RELEASED (MOSFET Q1 gate through U1)"),
    Pin("BRAKE_R", "P8_10", "AC24", "GPIO0_16", 7, 0x40, Z, "out", "3.3 V", "brake",
        "high = right brake RELEASED (MOSFET Q2 gate through U1)"),
    Pin("DRV_ARM", "P8_14", "AF27", "GPIO0_75", 7, 0x130, Z, "out", "3.3 V", "motor",
        "DEAD-MAN: square wave, one rising edge at least every 5 ms (nominal 500 Hz - "
        "1 kHz from the 1 kHz thread). Monostable U3 enables the level shifter U1 only "
        "while the edges keep coming; static high, static low or hi-Z = all 8 outputs "
        "off within ~10 ms (motors off, brakes applied)"),
    Pin("ESTOP_SENSE", "P8_12", "AH28", "GPIO0_59", 7, 0xF0, Z, "in", "3.3 V", "safety",
        "optocoupler U2 on the brake supply (taken after the e-stop button), pull-up to "
        "3V3: LOW = e-stop loop closed, HIGH = e-stop pressed, fuse blown or wire broken"),
    # ---- current / voltage sense: MCU_ADC0 (1.8 V!) -----------------------------
    Pin("IS_L_FWD", "P9_39", "K25", "MCU_ADC0_AIN0", 0, 0x130, Z + " (MCU_ADC0)", "analog",
        "0..1.8 V", "adc", "left R_IS through divider (header <= 1.8 V; the board halves it again: 10 k + 10 k)", ball_off="AJ28", pad_off=0xDC,
        domain="WKUP"),
    Pin("IS_L_REV", "P9_40", "K26", "MCU_ADC0_AIN1", 0, 0x134, Z + " (MCU_ADC0)", "analog",
        "0..1.8 V", "adc", "left L_IS through divider", ball_off="AA26", pad_off=0x148,
        domain="WKUP"),
    Pin("IS_R_FWD", "P9_33", "K24", "MCU_ADC0_AIN4", 0, 0x140, Z + " (MCU_ADC0)", "analog",
        "0..1.8 V", "adc", "right R_IS through divider", ball_off="AC28", pad_off=0xCC,
        domain="WKUP"),
    Pin("IS_R_REV", "P9_36", "K27", "MCU_ADC0_AIN5", 0, 0x144, Z + " (MCU_ADC0)", "analog",
        "0..1.8 V", "adc", "right L_IS through divider", ball_off="AH29", pad_off=0xE4,
        domain="WKUP"),
    Pin("VBAT_SENSE", "P9_35", "K29", "MCU_ADC0_AIN6", 0, 0x148, Z + " (MCU_ADC0)", "analog",
        "0..1.8 V", "adc", "battery voltage through 180 k : 10 k (29.2 V = 1.04 V at the header with the board's 20 k load)", ball_off="AH27",
        pad_off=0xE0, domain="WKUP"),
    Pin("VMOT_SENSE", "P9_37", "K28", "MCU_ADC0_AIN2", 0, 0x138, Z + " (MCU_ADC0)", "analog",
        "0..1.8 V", "adc", "motor bus voltage through 180 k : 10 k (same scale as VBAT_SENSE): "
        "e-stop open but VMOT high = contactor welded or regeneration; inhibit drive above 27.4 V",
        ball_off="AG28", pad_off=0xE8, domain="WKUP", status="proposed"),
    # ---- IMUs + compass: I2C (the user's stock is I2C: 2 x MPU-6050 + LIS3MDL board) ----
    Pin("I2C_SCL", "P9_19", "W5", "I2C2_SCL", 4, 0x208, Z, "od", "3.3 V", "imu",
        "main_i2c2 (proposed to opus): open drain, pull-ups are on the sensor breakouts; "
        "Linux must release main_i2c2", ball_off="AF29", pad_off=0x13C, status="proposed"),
    Pin("I2C_SDA", "P9_20", "W6", "I2C2_SDA", 4, 0x20C, Z, "od", "3.3 V", "imu",
        "main_i2c2 (proposed to opus)", ball_off="AE25", pad_off=0x138, status="proposed"),
    Pin("IMU1_INT", "P8_15", "AB29", "GPIO0_61", 7, 0xF8, Z, "in", "3.3 V", "imu",
        "INT of IMU 1 (MPU-6050 at 0x68), optional"),
    Pin("IMU2_INT", "P8_16", "AB28", "GPIO0_62", 7, 0xFC, Z, "in", "3.3 V", "imu",
        "INT of IMU 2 (MPU-6050 at 0x69), optional"),
    # ---- GPS: main_uart6 (fixed) ------------------------------------------------
    Pin("GPS_RX", "P9_14", "U27", "UART6_RXD", 3, 0x178, Z, "in", "3.3 V", "gps",
        "AI-64 receives: wire to the GPS module's TX", status="fixed"),
    Pin("GPS_TX", "P9_16", "U24", "UART6_TXD", 3, 0x17C, Z, "out", "3.3 V", "gps",
        "AI-64 transmits: wire to the GPS module's RX", status="fixed"),
    # ---- ExpressLRS: main_uart8 (pascal 2026-11-19; NOT uart4 on the analog pins)
    Pin("ELRS_RX", "P8_28", "Y24", "UART8_RXD", 14, 0x124, Z, "in", "3.3 V", "radio",
        "AI-64 receives: wire to the receiver's TX (MAVLink, 460800 baud)", status="agreed"),
    Pin("ELRS_TX", "P8_29", "AA25", "UART8_TXD", 14, 0x128, Z, "out", "3.3 V", "radio",
        "AI-64 transmits: wire to the receiver's RX", status="agreed"),
]

# Power pins of the cape headers used by the design.
POWER_PINS = {
    "GND": ["P9_1", "P9_2", "P8_1", "P8_2", "P9_43", "P9_44", "P9_45", "P9_46"],
    "3V3": ["P9_3", "P9_4"],
    "VDD_ADC (1.8 V)": ["P9_32"],
    "GND_ADC": ["P9_34"],
}

# Header pins that must NOT be used for this design, and why.
AVOID = [
    ("P8_24", "AD20", "BOOTMODE0 strap (latched at PORz release)"),
    ("P9_22", "AC22", "BOOTMODE1 strap: used as SPI6_CLK only, never pull it"),
    ("P8_04", "AC29", "BOOTMODE2 strap"),
    ("P8_46", "Y25", "BOOTMODE3 strap"),
    ("P9_30", "V6", "BOOTMODE4 strap"),
    ("P9_29", "V5", "BOOTMODE5 strap"),
    ("P8_42", "AB27", "BOOTMODE6 strap"),
    ("P8_11", "AB24", "BOOTMODE7 strap (also PRG0_PRU0_GPO17): the 10 k pull-down "
                      "a motor input needs would change the boot mode"),
    ("P9_17 / P9_18 / P9_21 / P9_22 / P9_23", "AC21 / AH22 / AJ22 / AC22 / AG20",
     "McSPI6 (CS0, D1, D0, CLK, CS1): reserved for a later SPI IMU, not wired on this board"),
    ("P9_24 / P9_26", "Y5 / Y1", "main_uart2: reserved by the TI firmware (pascal)"),
    ("P9_38", "L28+AG27", "analog input AIN3 (spare): never a 3.3 V digital signal "
                          "(old UART4 plan dropped; P9_37 = AIN2 is now VMOT_SENSE)"),
]

BY_SIGNAL = {p.signal: p for p in PINS}
BY_HEADER = {p.header: p for p in PINS}


def label(signal):
    """'P8_19 PWM_L_FWD' style label used on every diagram."""
    p = BY_SIGNAL[signal]
    return f"{p.header} {p.signal}"


def check():
    seen = {}
    for p in PINS:
        assert p.header not in seen, f"header pin used twice: {p.header}"
        seen[p.header] = p
        for h, b, _ in AVOID:
            if p.header in h.split(" / "):
                raise AssertionError(f"{p.signal} on reserved pin {p.header}")
    balls = [p.ball for p in PINS] + [p.ball_off for p in PINS if p.ball_off]
    assert len(balls) == len(set(balls)), "ball used twice"


check()
