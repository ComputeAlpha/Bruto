# Bruto-Quattro — Hardware Manual

Board revision 1, December 2026. Design files: [`boards/quattro`](../boards/quattro).

The Bruto-Quattro is an Arduino Mega-sized board with **four RP2354B microcontrollers** joined in a ring. The pins on the headers are shared out between the four chips, so it does not behave like a normal single-MCU board. Read section 1 before you connect or program anything.

![Top of the board](../boards/quattro/docs/quattro_pcb-top.png)

> **Status.** The design passes KiCad's electrical and layout checks, but no board has been built or tested yet, and this repository contains no firmware for it. Statements marked **(untested)** are calculations or expectations to confirm on the first boards.

This manual describes the board as built and was written from the final netlist. Where it differs from [`quattro_spec.md`](quattro_spec.md), the original plan, this manual is right. The differences are listed in [section 14](#14-differences-from-the-original-spec).

## Contents

1. [What is different about this board](#1-what-is-different-about-this-board)
2. [Specifications](#2-specifications)
3. [Board tour](#3-board-tour)
4. [IO](#4-io)
5. [Interconnects](#5-interconnects)
6. [Reset, boot and programming](#6-reset-boot-and-programming)
7. [Clock](#7-clock)
8. [Power](#8-power)
9. [USB](#9-usb)
10. [Memory](#10-memory)
11. [LEDs](#11-leds)
12. [Writing firmware](#12-writing-firmware)
13. [First power-up and testing](#13-first-power-up-and-testing)
14. [Differences from the original spec](#14-differences-from-the-original-spec)
15. [Known limits](#15-known-limits)

Appendices: [A. Full GPIO map](#appendix-a-full-gpio-map) · [B. Test pads](#appendix-b-test-pads) · [C. Ring trace lengths](#appendix-c-ring-trace-lengths) · [D. Design files and references](#appendix-d-design-files-and-references)

---

## 1. What is different about this board

| On a normal board | On the Quattro |
|---|---|
| One MCU owns every pin | Each pin belongs to **one of four chips**. A program on chip 0 cannot touch D22 directly. |
| One program | **Four programs**, one in each chip's own flash. |
| USB programs the MCU | USB-C reaches **chip 0 only**. Chips 1–3 are programmed over SWD, by chip 0 or by a debug probe. |
| SDA/SCL beside AREF belong to the main MCU | They belong to **chip 1**. An I2C shield on those pins is out of chip 0's direct reach. |
| SPI is on D10–D13 or the ICSP header | D10–D13 is SPI on **chip 0**. The Mega SPI pins D50–D53 are on **chip 3**. There is **no ICSP header**. |
| Mega IO is 5 V | IO is **3.3 V only**. Do not connect 5 V signals or 5 V-output shields. |
| The 5V pin can power the board | The 5V pins are **outputs**. USB-C is the only power input. |
| A crystal per MCU | One 12 MHz oscillator drives all four chips. |

Pins are written as **chip.GPIO** here and on the silkscreen: `1.26` means GPIO26 of chip 1.

## 2. Specifications

| Item | Value |
|---|---|
| MCUs | 4 × RP2354B, each with two cores (Arm Cortex-M33 or RISC-V Hazard3) at up to 150 MHz |
| Memory per chip | 520 KB SRAM, 2 MB flash inside the package, 8 MB external PSRAM |
| Memory in total | 2 MB SRAM (approx.), 8 MB flash, 32 MB PSRAM. **Not shared**: each chip sees only its own. |
| Header IO | 54 digital (D0–D53) and 16 analog-capable (A0–A15) |
| IO level | 3.3 V |
| Interconnect | One-way ring, 4 data + clock + READY per link, plus a shared SYNC line |
| USB | USB-C device (chip 0) and USB-A host (chip 1), both full speed, 12 Mbit/s |
| Power input | USB-C, 5 V, up to 3 A |
| 3.3 V supply | TLV62569 buck converter, 2 A rated |
| Indicators | 70 pin LEDs, 1 power, 1 user, 8 addressable RGB |
| Debug | 4 × 3-pin JST SH, Raspberry Pi debug connector pinout |
| Board | 101.6 × 53.3 mm, 1.6 mm, 4 copper layers, parts on both sides |
| Mounting holes | 4 × 3.2 mm at Arduino Mega positions. The two extra inner holes of a Mega are left out. |

## 3. Board tour

USB on the left. Chips are arranged in a 2 × 2 window, with pin 1 at the top left of each.

```
        +-----------+-----------+
        |  Chip 0   |  Chip 1   |
        +-----------+-----------+
        |  Chip 2   |  Chip 3   |
        +-----------+-----------+
```

| Item | Where | Purpose |
|---|---|---|
| RESET (SW1) | Top left | Resets all four chips |
| USB-C (J1) | Left edge, upper | Power input, and USB for chip 0 |
| LED bar (RGB1–4) | Left edge, between the USB ports | Four RGB LEDs driven by chip 0. RGB1 is at the top. |
| PWR, USER LEDs | Just inside the LED bar | Power (blue), user LED on chip 0 (green) |
| USB-A (J2) | Left edge, lower | USB host port, chip 1 |
| BOOT (SW2) | Bottom left | Puts chip 0 in USB boot mode when held during reset |
| Process LEDs (RGB101, 201, 301, 401) | Beside each chip | One RGB LED per chip |
| SWD 0–3 (J101, J201, J301, J401) | Right, top to bottom | Debug connector for each chip |
| Pin LEDs | Beside the headers | One per D and A pin |
| Test pads | Back | Every ring signal, SYNC and chip 1's spare pins ([Appendix B](#appendix-b-test-pads)) |

## 4. IO

![Pinout](images/quattro_pinout.svg)

### 4.1 Who owns what

| Chip | Header pins | Main job |
|---|---|---|
| **0** | D0–D13, A0–A5 (the UNO set) | USB-C device, manager and programmer for the others |
| **1** | D14–D31, A6–A7, SDA/SCL beside AREF | Serial ports, I2C, USB-A host |
| **2** | D32–D43, A8–A11 | General IO |
| **3** | D44–D53, A12–A15 | General IO, Mega SPI pins |

### 4.2 Electrical limits

- **3.3 V only.** Never exceed 3.3 V on an A pin: those pads are not 5 V tolerant. The RP2350 datasheet lists its digital-only pads as tolerating 5.5 V while the chip is powered, but this board is not designed or marked for 5 V signals.
- **Current:** each pin can be set to 2, 4, 8 or 12 mA drive (4 mA is the default). The total sourced by all GPIOs of one chip must stay below 100 mA, and so must the total sunk.
- **Indicator load:** every header pin also has a MOSFET gate (tens of pF) and 1 MΩ to ground. This is harmless for digital signals. It can shift readings from high-impedance analog sources, so buffer sources above roughly 10 kΩ.
- **ADC range:** 0 to 3.3 V. The AREF pin is not connected, and the reference is the filtered 3.3 V supply.
- **After reset** the RP2350 pulls GPIOs down weakly, so pins are low until firmware sets them. The exceptions are D20 and D21, which have 4.7 kΩ pull-ups.

### 4.3 Pin tables

The SPI, UART and I2C columns show what the RP2350's hardware can put on that pin. `CTS / TX*` means the pin is CTS in the normal UART function and TX in the alternative one. Any pin can also be a plain GPIO or be driven by PIO.

#### Chip 0: D0–D13, A0–A5

| Pin | Chip | GPIO | PWM | ADC | SPI | UART | I2C | Usual use / note |
|---|---|---|---|---|---|---|---|---|
| **D0** | 0 | GPIO1 | PWM0B |  | SPI0 CSn | UART0 RX | I2C0 SCL | Serial RX |
| **D1** | 0 | GPIO0 | PWM0A |  | SPI0 RX | UART0 TX | I2C0 SDA | Serial TX |
| **D2** | 0 | GPIO2 | PWM1A |  | SPI0 SCK | UART0 CTS / TX* | I2C1 SDA |  |
| **D3** | 0 | GPIO3 | PWM1B |  | SPI0 TX | UART0 RTS / RX* | I2C1 SCL |  |
| **D4** | 0 | GPIO4 | PWM2A |  | SPI0 RX | UART1 TX | I2C0 SDA |  |
| **D5** | 0 | GPIO5 | PWM2B |  | SPI0 CSn | UART1 RX | I2C0 SCL |  |
| **D6** | 0 | GPIO6 | PWM3A |  | SPI0 SCK | UART1 CTS / TX* | I2C1 SDA |  |
| **D7** | 0 | GPIO7 | PWM3B |  | SPI0 TX | UART1 RTS / RX* | I2C1 SCL |  |
| **D8** | 0 | GPIO8 | PWM4A |  | SPI1 RX | UART1 TX | I2C0 SDA |  |
| **D9** | 0 | GPIO9 | PWM4B |  | SPI1 CSn | UART1 RX | I2C0 SCL |  |
| **D10** | 0 | GPIO29 | PWM6B |  | SPI1 CSn | UART0 RX | I2C0 SCL | SPI SS |
| **D11** | 0 | GPIO31 | PWM7B |  | SPI1 TX | UART0 RTS / RX* | I2C1 SCL | SPI MOSI |
| **D12** | 0 | GPIO28 | PWM6A |  | SPI1 RX | UART0 TX | I2C0 SDA | SPI MISO |
| **D13** | 0 | GPIO30 | PWM7A |  | SPI1 SCK | UART0 CTS / TX* | I2C1 SDA | SPI SCK |
| **A0** | 0 | GPIO40 | PWM8A | ADC0 | SPI1 RX | UART1 TX | I2C0 SDA |  |
| **A1** | 0 | GPIO41 | PWM8B | ADC1 | SPI1 CSn | UART1 RX | I2C0 SCL |  |
| **A2** | 0 | GPIO42 | PWM9A | ADC2 | SPI1 SCK | UART1 CTS / TX* | I2C1 SDA |  |
| **A3** | 0 | GPIO43 | PWM9B | ADC3 | SPI1 TX | UART1 RTS / RX* | I2C1 SCL |  |
| **A4** | 0 | GPIO44 | PWM10A | ADC4 | SPI1 RX | UART0 TX | I2C0 SDA | I2C SDA (UNO style), no pull-up fitted |
| **A5** | 0 | GPIO45 | PWM10B | ADC5 | SPI1 CSn | UART0 RX | I2C0 SCL | I2C SCL (UNO style), no pull-up fitted |

D0/D1 are crossed relative to GPIO0/GPIO1, so that D0 is RX and D1 is TX as on an Arduino. Chip 0 has no spare GPIO.

#### Chip 1: D14–D31, A6–A7

| Pin | Chip | GPIO | PWM | ADC | SPI | UART | I2C | Usual use / note |
|---|---|---|---|---|---|---|---|---|
| **D14** | 1 | GPIO8 | PWM4A |  | SPI1 RX | UART1 TX | I2C0 SDA | Serial3 TX (PIO) |
| **D15** | 1 | GPIO9 | PWM4B |  | SPI1 CSn | UART1 RX | I2C0 SCL | Serial3 RX (PIO) |
| **D16** | 1 | GPIO4 | PWM2A |  | SPI0 RX | UART1 TX | I2C0 SDA | Serial2 TX |
| **D17** | 1 | GPIO5 | PWM2B |  | SPI0 CSn | UART1 RX | I2C0 SCL | Serial2 RX |
| **D18** | 1 | GPIO0 | PWM0A |  | SPI0 RX | UART0 TX | I2C0 SDA | Serial1 TX |
| **D19** | 1 | GPIO1 | PWM0B |  | SPI0 CSn | UART0 RX | I2C0 SCL | Serial1 RX |
| **D20** | 1 | GPIO2 | PWM1A |  | SPI0 SCK | UART0 CTS / TX* | I2C1 SDA | SDA, 4.7 kΩ pull-up, also the SDA pin by AREF |
| **D21** | 1 | GPIO3 | PWM1B |  | SPI0 TX | UART0 RTS / RX* | I2C1 SCL | SCL, 4.7 kΩ pull-up, also the SCL pin by AREF |
| **D22** | 1 | GPIO26 | PWM5A |  | SPI1 SCK | UART1 CTS / TX* | I2C1 SDA |  |
| **D23** | 1 | GPIO27 | PWM5B |  | SPI1 TX | UART1 RTS / RX* | I2C1 SCL |  |
| **D24** | 1 | GPIO28 | PWM6A |  | SPI1 RX | UART0 TX | I2C0 SDA |  |
| **D25** | 1 | GPIO29 | PWM6B |  | SPI1 CSn | UART0 RX | I2C0 SCL |  |
| **D26** | 1 | GPIO30 | PWM7A |  | SPI1 SCK | UART0 CTS / TX* | I2C1 SDA |  |
| **D27** | 1 | GPIO31 | PWM7B |  | SPI1 TX | UART0 RTS / RX* | I2C1 SCL |  |
| **D28** | 1 | GPIO32 | PWM8A |  | SPI0 RX | UART0 TX | I2C0 SDA |  |
| **D29** | 1 | GPIO33 | PWM8B |  | SPI0 CSn | UART0 RX | I2C0 SCL |  |
| **D30** | 1 | GPIO34 | PWM9A |  | SPI0 SCK | UART0 CTS / TX* | I2C1 SDA |  |
| **D31** | 1 | GPIO35 | PWM9B |  | SPI0 TX | UART0 RTS / RX* | I2C1 SCL |  |
| **A6** | 1 | GPIO46 | PWM11A | ADC6 | SPI1 SCK | UART0 CTS / TX* | I2C1 SDA |  |
| **A7** | 1 | GPIO47 | PWM11B | ADC7 | SPI1 TX | UART0 RTS / RX* | I2C1 SCL |  |

- UART1 can be on D14/D15 or D16/D17, not both. To use all three Mega serial ports, run the D14/D15 port from PIO.
- D20/D21 and the SDA/SCL pins beside AREF are the same two wires.
- D24–D27 can be used as a full SPI1 port, and D28–D31 as a full SPI0 port.
- Spare: GPIO10 and GPIO36–45, on test pads TP29–TP39. GPIO40–45 are ADC0–5.

#### Chip 2: D32–D43, A8–A11

| Pin | Chip | GPIO | PWM | ADC | SPI | UART | I2C | Usual use / note |
|---|---|---|---|---|---|---|---|---|
| **D32** | 2 | GPIO0 | PWM0A |  | SPI0 RX | UART0 TX | I2C0 SDA |  |
| **D33** | 2 | GPIO1 | PWM0B |  | SPI0 CSn | UART0 RX | I2C0 SCL |  |
| **D34** | 2 | GPIO2 | PWM1A |  | SPI0 SCK | UART0 CTS / TX* | I2C1 SDA |  |
| **D35** | 2 | GPIO3 | PWM1B |  | SPI0 TX | UART0 RTS / RX* | I2C1 SCL |  |
| **D36** | 2 | GPIO4 | PWM2A |  | SPI0 RX | UART1 TX | I2C0 SDA |  |
| **D37** | 2 | GPIO5 | PWM2B |  | SPI0 CSn | UART1 RX | I2C0 SCL |  |
| **D38** | 2 | GPIO6 | PWM3A |  | SPI0 SCK | UART1 CTS / TX* | I2C1 SDA |  |
| **D39** | 2 | GPIO7 | PWM3B |  | SPI0 TX | UART1 RTS / RX* | I2C1 SCL |  |
| **D40** | 2 | GPIO8 | PWM4A |  | SPI1 RX | UART1 TX | I2C0 SDA |  |
| **D41** | 2 | GPIO9 | PWM4B |  | SPI1 CSn | UART1 RX | I2C0 SCL |  |
| **D42** | 2 | GPIO10 | PWM5A |  | SPI1 SCK | UART1 CTS / TX* | I2C1 SDA | **same PWM channel as D43** |
| **D43** | 2 | GPIO26 | PWM5A |  | SPI1 SCK | UART1 CTS / TX* | I2C1 SDA | **same PWM channel as D42** |
| **A8** | 2 | GPIO40 | PWM8A | ADC0 | SPI1 RX | UART1 TX | I2C0 SDA |  |
| **A9** | 2 | GPIO41 | PWM8B | ADC1 | SPI1 CSn | UART1 RX | I2C0 SCL |  |
| **A10** | 2 | GPIO42 | PWM9A | ADC2 | SPI1 SCK | UART1 CTS / TX* | I2C1 SDA |  |
| **A11** | 2 | GPIO43 | PWM9B | ADC3 | SPI1 TX | UART1 RTS / RX* | I2C1 SCL |  |

> **D42 and D43 share one PWM channel** (5A). If both use hardware PWM they output the same signal. For two different duty cycles, drive one of them from PIO.

Unused pins on chip 2 (GPIO27–39 and 44–47) are not brought out.

#### Chip 3: D44–D53, A12–A15

| Pin | Chip | GPIO | PWM | ADC | SPI | UART | I2C | Usual use / note |
|---|---|---|---|---|---|---|---|---|
| **D44** | 3 | GPIO4 | PWM2A |  | SPI0 RX | UART1 TX | I2C0 SDA |  |
| **D45** | 3 | GPIO5 | PWM2B |  | SPI0 CSn | UART1 RX | I2C0 SCL |  |
| **D46** | 3 | GPIO6 | PWM3A |  | SPI0 SCK | UART1 CTS / TX* | I2C1 SDA |  |
| **D47** | 3 | GPIO7 | PWM3B |  | SPI0 TX | UART1 RTS / RX* | I2C1 SCL |  |
| **D48** | 3 | GPIO8 | PWM4A |  | SPI1 RX | UART1 TX | I2C0 SDA |  |
| **D49** | 3 | GPIO9 | PWM4B |  | SPI1 CSn | UART1 RX | I2C0 SCL |  |
| **D50** | 3 | GPIO0 | PWM0A |  | SPI0 RX | UART0 TX | I2C0 SDA | SPI MISO |
| **D51** | 3 | GPIO3 | PWM1B |  | SPI0 TX | UART0 RTS / RX* | I2C1 SCL | SPI MOSI |
| **D52** | 3 | GPIO2 | PWM1A |  | SPI0 SCK | UART0 CTS / TX* | I2C1 SDA | SPI SCK |
| **D53** | 3 | GPIO1 | PWM0B |  | SPI0 CSn | UART0 RX | I2C0 SCL | SPI SS |
| **A12** | 3 | GPIO40 | PWM8A | ADC0 | SPI1 RX | UART1 TX | I2C0 SDA |  |
| **A13** | 3 | GPIO41 | PWM8B | ADC1 | SPI1 CSn | UART1 RX | I2C0 SCL |  |
| **A14** | 3 | GPIO42 | PWM9A | ADC2 | SPI1 SCK | UART1 CTS / TX* | I2C1 SDA |  |
| **A15** | 3 | GPIO43 | PWM9B | ADC3 | SPI1 TX | UART1 RTS / RX* | I2C1 SCL |  |

Unused pins on chip 3 (GPIO10, 26–39 and 44–47) are not brought out.

### 4.4 Header layout

| Header | Position | Pins, left to right |
|---|---|---|
| J3 | Top left | SCL · SDA · AREF (nc) · GND · D13 · D12 · D11 · D10 · D9 · D8 |
| J4 | Top middle | D7 · D6 · D5 · D4 · D3 · D2 · D1 · D0 |
| J5 | Top right | D14 · D15 · D16 · D17 · D18 · D19 · D20 · D21 |
| J6 | Bottom left, power | NC · IOREF (3V3) · RESET · 3V3 · 5V · GND · GND · NC (VIN position) |
| J7 | Bottom middle | A0 · A1 · A2 · A3 · A4 · A5 · A6 · A7 |
| J8 | Bottom right | A8 · A9 · A10 · A11 · A12 · A13 · A14 · A15 |

**J9, the 2 × 18 header on the right edge:**

| Row (from top) | Left column | Right column |
|---|---|---|
| 1 | 5V | 5V |
| 2 | D22 | D23 |
| 3 | D24 | D25 |
| 4 | D26 | D27 |
| 5 | D28 | D29 |
| 6 | D30 | D31 |
| 7 | D32 | D33 |
| 8 | D34 | D35 |
| 9 | D36 | D37 |
| 10 | D38 | D39 |
| 11 | D40 | D41 |
| 12 | D42 | D43 |
| 13 | D44 | D45 |
| 14 | D46 | D47 |
| 15 | D48 | D49 |
| 16 | D50 | D51 |
| 17 | D52 | D53 |
| 18 | GND | GND |

### 4.5 PWM, PIO and timing rules

- **PWM:** two pins on the same PWM *slice* (the number) share one frequency. The letter (A or B) is the separate duty cycle. Apart from D42/D43, every header pin has its own channel within its chip.
- **PIO window:** one PIO block reaches 32 consecutive GPIOs, either 0–31 or 16–47. The ring transmit pins (12–17) need the low window, and the receive pins (20–25) fit in either. Header pins on GPIO0–15 need the low window, and pins on GPIO32–47 need the high one, so they cannot share a PIO block.
- **Across chips:** pins on different chips cannot be switched by one instruction. Use the SYNC line ([5.3](#53-sync)) to line up actions.

### 4.6 Shield compatibility

| Shield type | Works? |
|---|---|
| 3.3 V UNO shield using D0–D13 and A0–A5 | Yes, from chip 0 |
| Using SDA/SCL beside AREF | Only through chip 1. On chip 0, I2C is on A4/A5, without pull-ups. |
| Using SPI from the ICSP header | No, there is no ICSP header |
| Mega shield using D50–D53 SPI | Yes, from chip 3 |
| Drives 5 V into any pin | **No, risk of damage** |
| Powers the board through VIN or 5V | **No.** VIN is not connected, and 5V is an output. |

### 4.7 Coming from the Bruto-DUO

DUO firmware will not run unchanged on chip 0:

| Function | DUO GPIO | Quattro chip 0 GPIO |
|---|---|---|
| D0–D9, A0–A5 | 1, 0, 2–9, 40–45 | the same |
| D10 / D11 / D12 / D13 | 13 / 15 / 12 / 14 | **29 / 31 / 28 / 30** (still SPI1) |
| SDA / SCL beside AREF | 20 / 21 | **on chip 1**, GPIO2 / 3 |
| User LED | 25 | **39** |
| RGB LEDs | 22 | **10** (bar), **11** (process LED) |
| PSRAM chip select | 47 (DLX only) | **19** |
| Clock | crystal | external oscillator |
| SWD connector | 2.54 mm header | JST SH |

On the Quattro, GPIO12–25 are used by the ring. DUO code that drives GPIO12–15, 20–22 or 25 would drive ring signals instead.

---

## 5. Interconnects

![Interconnects](images/quattro_interconnect.svg)

There are four ways for the chips to reach each other:

| Path | Wires | Use |
|---|---|---|
| Ring | 6 per link | Data between chips |
| SYNC | 1, shared | A common moment in time |
| SWD | 2 per target, from chip 0 | Programming and debugging chips 1–3 |
| Reset | 1 per target, from chip 0 | Restarting chips 1–3 one at a time |

### 5.1 The ring

Data travels one way: **chip 0 → 1 → 2 → 3 → 0**. A message for the previous chip therefore passes through the other two first. The GPIO numbers are the same on every chip, so one ring driver works on all four.

| Signal | Sender GPIO | Receiver GPIO | Direction | Parts |
|---|---|---|---|---|
| DATA0 | 12 | 20 | forward | 33 Ω at the sender |
| DATA1 | 13 | 21 | forward | 33 Ω at the sender |
| DATA2 | 14 | 22 | forward | 33 Ω at the sender |
| DATA3 | 15 | 23 | forward | 33 Ω at the sender |
| CLK | 16 | 24 | forward | 33 Ω at the sender |
| READY | 17 (input) | 25 (output) | **backward** | 33 Ω at the receiver, 10 kΩ pull-down |

Each chip therefore transmits on GPIO12–17 and receives on GPIO20–25. The links are named by their ends: **L01, L12, L23, L30**.

- **Transmit** with PIO, or with the RP2350's HSTX block, which can drive GPIO12–19.
- **Receive** with PIO. HSTX is output-only.
- The sender's clock travels with the data, so the receiver samples on that clock and does not depend on matched clocks between chips.
- Clock edge, single or double data rate, framing and error checking are all up to firmware.

**READY** is the receiver's "you may send" signal, active high. The pull-down holds it low while the next chip is in reset or not running, so a sender that respects READY stops by itself. READY is plain GPIO at both ends, so firmware could reverse it and use it as a frame signal. If you do that, make GPIO25 an input before GPIO17 becomes an output.

**Raw speed** (before framing, at single data rate, 4 bits per clock):

| Ring clock | Per link | Note |
|---|---|---|
| 12.5 MHz | 50 Mbit/s, 6.25 MB/s | Suggested starting point |
| 25 MHz | 100 Mbit/s, 12.5 MB/s | (untested) |
| 37.5 MHz | 150 Mbit/s, 18.75 MB/s | (untested) |

All four links can carry data at once. The real limit has to be measured. Length differences within a link add at most about 0.15 ns of skew ([Appendix C](#appendix-c-ring-trace-lengths)), which is small beside a 40 ns bit at 25 MHz. The PIO receiver's sampling is likely to be the limit first.

### 5.2 Suggested ring protocol

This is a starting point, not something that exists yet:

1. Start at 12.5 MHz using PIO at both ends.
2. Send packets: a header word (destination, source, type, length), the data, then a CRC word.
3. Each chip keeps packets addressed to it and forwards the rest. A sender removes its own packet if it comes all the way round.
4. Pause at a word boundary while READY is low.
5. Keep enough receive buffer space for what is still in flight after READY drops.
6. Raise the clock only once the CRC error count stays at zero.

A ring can deadlock if every chip waits for the next one to free a buffer. Always reserve room to forward, for example by letting a chip add a new packet only when it has space for two.

### 5.3 SYNC

SYNC joins **GPIO18 of all four chips**, with a 2.2 kΩ pull-up to 3.3 V. It idles high, and any chip may pull it low.

> **Never drive SYNC high.** Two chips driving opposite levels would short their outputs together. Set the output value to 0 once, then switch only the output *enable*.

Use the falling edge as the common time reference, because it is actively driven. The rising edge is slower: the pull-up gives an estimated time constant of 0.1 µs or less.

### 5.4 Chip 0's control lines

| Target | SWCLK | SWDIO | Reset |
|---|---|---|---|
| Chip 1 | GPIO32 | GPIO33 | GPIO26 |
| Chip 2 | GPIO34 | GPIO35 | GPIO27 |
| Chip 3 | GPIO36 | GPIO37 | GPIO38 |

Each line has a 470 Ω series resistor. Each SWD connector joins the target through 100 Ω, so a debug probe overrides chip 0 if both are active, and neither is damaged. Don't rely on this for normal use: only one of them should talk at a time.

- **Reset lines:** drive low to hold the target in reset, and set to input to release. Never drive them high.
- **SWD lines:** keep them as inputs with **pulls disabled** when idle. The RP2350's default pull-down on these pins works against the target's own SWD pull-up and leaves the line near mid-level.

---

## 6. Reset, boot and programming

### 6.1 Reset

| Source | Resets |
|---|---|
| RESET button | All four chips |
| RESET pin on J6 (pull low) | All four chips |
| Chip 0 GPIO26 / 27 / 38 | Chip 1 / 2 / 3 only |
| Power-up | All four chips |

A diode from each chip to the shared reset line keeps them separate, so chip 0 can reset one target without resetting itself.

**All chips start on their own at power-up.** Chip 0 does not have to release them. If the start order matters, have chip 0 hold the others in reset early in its own start-up, or have every chip wait for a message on the ring.

### 6.2 Programming chip 0

1. Hold **BOOT**, press and release **RESET**, then let go of BOOT.
2. Chip 0 appears on the PC as a USB drive.
3. Copy a UF2 file to it, or use `picotool`.

This always works, whatever is in chip 0's flash, because the boot code is in ROM. Pressing RESET also restarts chips 1–3, which run their own flash as usual.

### 6.3 Programming chips 1–3

**With a debug probe** (works today, no board firmware needed). Connect a Raspberry Pi Debug Probe, or a Pico running debugprobe firmware, to the SWD connector for that chip:

| Pin | Signal |
|---|---|
| 1 | SWCLK |
| 2 | GND |
| 3 | SWDIO |

```
openocd -f interface/cmsis-dap.cfg -f target/rp2350.cfg \
        -c "adapter speed 5000" \
        -c "program chip1.elf verify reset exit"
```

Power the board from USB-C at the same time, because the SWD connector carries no power. If chip 0 is running firmware that uses the SWD lines, stop it first.

**Through chip 0** (hardware is ready, firmware still to be written). The intended method:

1. The PC sends the image to chip 0 over USB.
2. Chip 0 resets the target and connects over SWD. After reset the RP2350's debug port is dormant, so send the dormant-to-SWD wake-up sequence first.
3. Chip 0 loads a small flash routine into the target's RAM, writes the image and verifies it.
4. Chip 0 releases reset.
5. Program chip 0 last.

### 6.4 Recovery

| Problem | What to do |
|---|---|
| Chip 0 firmware is broken | BOOT + RESET, then load a new UF2 |
| Chip 1, 2 or 3 firmware is broken | Use its SWD connector |
| SWD cannot attach because the firmware crashes early | Hold that chip's BOOTSEL pad (TP26, TP27 or TP28, on the back) to GND **through a 1 kΩ resistor** while pressing RESET. It stays in the boot ROM and SWD can attach. |

### 6.5 Which chip am I?

The board has **no ID pins**. Every chip sees the same wiring on its common pins, so firmware cannot tell which position it is in just by reading a GPIO. Build a separate image for each chip with its number compiled in, or have chip 0 assign numbers in the first ring message: whoever gets it first is chip 1, the next is chip 2, and so on.

---

## 7. Clock

```
12 MHz oscillator (Y1) → LMK1C1104 buffer (U5) → 33 Ω → XIN of chip 0
                                               → 33 Ω → XIN of chip 1
                                               → 33 Ω → XIN of chip 2
                                               → 33 Ω → XIN of chip 3
```

- XOUT is not connected on any chip. There are no crystals.
- All four chips run from the same source, so with the same PLL settings their clocks **do not drift apart**. The *phase* between chips is still unknown after each start-up.
- 12 MHz is what the boot ROM expects, so USB boot works without special settings. The RP2350 datasheet explicitly allows an external clock on XIN for BOOTSEL mode.
- For your own firmware, the datasheet says to set the XOSC to pass the XIN signal through, with its oscillator circuit disabled. The normal SDK start-up, which enables the oscillator, is expected to work too **(untested)**. Check this first on a new board.
- The trace from the buffer to each XIN is 15 to 39 mm long. The resulting offset of up to about 0.2 ns is constant and does not matter for the ring, which carries its own clock.

---

## 8. Power

```
USB-C 5 V → 3 A resettable fuse → 5 V rail ─┬→ TLV62569 buck (2 A) → 3.3 V → chips, PSRAM, pin LEDs, 3V3 pin
                                            ├→ TPS2553 switch → USB-A port
                                            ├→ RGB LEDs and their buffers
                                            └→ 5V header pins
3.3 V → each chip's own regulator → 1.1 V core
```

| Rail | Source | Limit |
|---|---|---|
| 5 V | USB-C, after fuse F1 | What the USB source offers, 3 A at most |
| 3.3 V | Buck converter U4 (set to 3.33 V) | 2 A for everything |
| 1.1 V | On-chip regulator in each chip | Internal use only |
| USB-A 5 V | U2 current limit | 1.17 A nominal (1.09 to 1.26 A) |

### 8.1 Budget

Planning estimates, not measurements:

| Load | Rail | Estimate |
|---|---|---|
| 4 MCUs | 3.3 V | 250–400 mA |
| 4 PSRAMs | 3.3 V | 60 mA |
| 70 pin LEDs, all on | 3.3 V | 90 mA |
| **Suggested limit for the 3V3 pin** | 3.3 V | **500 mA** |
| 8 RGB LEDs | 5 V | 120 mA |
| USB-A device | 5 V | up to 1 A |

A basic 500 mA USB port can run the board itself, but not a hungry USB-A device or heavy header loads as well.

### 8.2 Reading what the USB source offers

Chip 0 can measure the USB-C CC pins on **GPIO46 (CC1)** and **GPIO47 (CC2)**. Only one is active, depending on which way round the plug is, so use the higher reading:

| Voltage | Source offers |
|---|---|
| below 0.2 V | Nothing detected (for example an old A-to-C cable without the resistor) |
| about 0.4 V (0.2 to 0.66 V) | Standard USB current: 0.5 A, or 0.9 A on USB 3 |
| about 0.9 V (0.66 to 1.23 V) | 1.5 A |
| about 1.7 V (above 1.23 V) | 3 A |

Check this before turning on the USB-A port. The board only reads the advertised current. It does not negotiate higher voltages.

### 8.3 Cautions

- **Do not feed 5 V into the 5V pins** while USB-C is connected. There is no reverse protection, so the two supplies would push against each other.
- **Do not feed the 3V3 pin.** It is the converter's output.
- The three 5V pins (one on J6, two on J9) come straight from the fuse and have no separate limit.

---

## 9. USB

| Port | Chip | Role |
|---|---|---|
| USB-C (J1) | 0 | Device: programming, serial and so on |
| USB-A (J2) | 1 | Host: keyboards, MIDI, storage and so on |

Both have ESD protection and 27 Ω series resistors. Both are full speed (12 Mbit/s), which is the RP2350's limit. The USB pins of chips 2 and 3 are not connected.

**USB-A power is off by default.** Chip 1 controls it:

| Chip 1 GPIO | Signal | Meaning |
|---|---|---|
| 6 | Enable | High turns the port on. 10 kΩ pull-down keeps it off at start-up. |
| 7 | Fault | **Low** means over-current or over-temperature. 10 kΩ pull-up. |

Chip 1 cannot see the USB-C source rating itself. Chip 0 should read it and tell chip 1 over the ring whether the port may be turned on.

The USB-A data pair is 84 and 91 mm long and is not a controlled 90 Ω pair. That should be acceptable at full speed **(untested)**.

---

## 10. Memory

| Memory | Size per chip | Where | Address |
|---|---|---|---|
| SRAM | 520 KB | in the chip | `0x20000000` |
| Flash | 2 MB | in the package | `0x10000000` |
| PSRAM | 8 MB, APS6404L | on the board | `0x11000000` |

The PSRAM is on every chip and is wired the same way: it shares the QSPI bus with the internal flash, with **GPIO19** as its chip select (the `XIP_CS1n` function) and a 10 kΩ pull-up.

- It is **not ready at reset**. Start-up code must set GPIO19 to `XIP_CS1n`, switch the PSRAM to quad mode, set the QMI timing for chip select 1 and enable writes.
- Suggested bus clock: 75 MHz (150 MHz system clock, divided by 2).
- Because the bus is shared, code running from flash and data in PSRAM compete with each other. Do not touch the PSRAM while erasing or writing flash, and check its timing settings afterwards.
- Keep stacks, interrupt handlers and fast loops in SRAM. Use the PSRAM for large buffers and tables.
- There is no shared memory. To use another chip's memory, send a request over the ring.

---

## 11. LEDs

| LED | Driven by | Notes |
|---|---|---|
| Pin LEDs, D0–D53 (green) and A0–A15 (yellow) | The pin itself | Lit when the pin is high. Not controlled separately. |
| PWR (blue) | 5 V rail | On when the board has 5 V. It does not prove that 3.3 V is present. |
| USER (green) | Chip 0 GPIO39 | High = on |
| LED bar, RGB1–4 | Chip 0 GPIO10 | WS2812-type, one chain of four |
| Process LEDs | GPIO11 of **each** chip | WS2812-type, one per chip |

- **D20 and D21 are lit when idle**, because of their I2C pull-ups. The LEDs of serial TX and RX pins are also lit when idle, because serial lines idle high.
- On A pins, the LED shows only that the voltage is above the MOSFET's threshold (about 1 to 2.5 V). It is not a level meter.
- The RGB LEDs run from 5 V, with a 5 V buffer on each data line, so any 3.3 V WS2812 driver works. Confirm the colour order (usually green, red, blue) on the first board.
- The process LEDs are intended for system status rather than user sketches. Suggested meaning: red = no ring, amber = ring up, green = application running.

---

## 12. Writing firmware

### 12.1 Two ways to use the board

| | One program | Four programs |
|---|---|---|
| Where your code runs | Chip 0 | All four chips |
| Chips 1–3 | Run a standard "IO server" that carries out requests | Run your own code |
| Reaching D22 | Send a request round the ring | Direct, from chip 1 |
| Delay on remote pins | Microseconds, and it varies | None on the chip's own pins |
| Good for | Simple sketches | Real-time work, parallel processing |

In either case, put time-critical work on the chip that owns the pin.

### 12.2 SDK settings, all chips

```c
#define PICO_RP2350A            0                  // 48-GPIO (QFN-80) variant
#define PICO_FLASH_SIZE_BYTES   (2 * 1024 * 1024)
#define PICO_PIO_USE_GPIO_BASE  1                  // PIO on GPIO32-47
```

### 12.3 Pin definitions

```c
// Same on all four chips
#define PIN_PROCESS_LED   11   // WS2812 data
#define PIN_RING_TX_D0    12   // D0-D3 on 12-15
#define PIN_RING_TX_CLK   16
#define PIN_RING_TX_READY 17   // input, from the next chip
#define PIN_SYNC          18   // open drain: never drive high
#define PIN_PSRAM_CS      19
#define PIN_RING_RX_D0    20   // D0-D3 on 20-23
#define PIN_RING_RX_CLK   24
#define PIN_RING_RX_READY 25   // output, to the previous chip

// Chip 0 only
#define PIN_LED_BAR       10
#define PIN_RESET_CHIP1   26   // drive low or float
#define PIN_RESET_CHIP2   27
#define PIN_RESET_CHIP3   38
#define PIN_SWCLK_CHIP1   32
#define PIN_SWDIO_CHIP1   33
#define PIN_SWCLK_CHIP2   34
#define PIN_SWDIO_CHIP2   35
#define PIN_SWCLK_CHIP3   36
#define PIN_SWDIO_CHIP3   37
#define PIN_USER_LED      39
#define PIN_CC1_SENSE     46   // ADC6
#define PIN_CC2_SENSE     47   // ADC7

// Chip 1 only
#define PIN_HOST_EN       6    // high = USB-A power on
#define PIN_HOST_FAULT_N  7    // low = fault
```

Arduino pin number to chip and GPIO. Index 0–53 is D0–D53, and 54–69 is A0–A15:

```c
typedef struct { uint8_t chip, gpio; } quattro_pin_t;

static const quattro_pin_t quattro_pins[70] = {
    {0, 1}, {0, 0}, {0, 2}, {0, 3}, {0, 4}, {0, 5}, {0, 6}, {0, 7}, {0, 8}, {0, 9},
    {0,29}, {0,31}, {0,28}, {0,30}, {1, 8}, {1, 9}, {1, 4}, {1, 5}, {1, 0}, {1, 1},
    {1, 2}, {1, 3}, {1,26}, {1,27}, {1,28}, {1,29}, {1,30}, {1,31}, {1,32}, {1,33},
    {1,34}, {1,35}, {2, 0}, {2, 1}, {2, 2}, {2, 3}, {2, 4}, {2, 5}, {2, 6}, {2, 7},
    {2, 8}, {2, 9}, {2,10}, {2,26}, {3, 4}, {3, 5}, {3, 6}, {3, 7}, {3, 8}, {3, 9},
    {3, 0}, {3, 3}, {3, 2}, {3, 1}, {0,40}, {0,41}, {0,42}, {0,43}, {0,44}, {0,45},
    {1,46}, {1,47}, {2,40}, {2,41}, {2,42}, {2,43}, {3,40}, {3,41}, {3,42}, {3,43}
};
```

### 12.4 Start-up checklist

Every chip:

1. Start the clocks from the external 12 MHz source ([section 7](#7-clock)).
2. Set GPIO18 (SYNC) to input, with its output value at 0.
3. Drive GPIO25 (READY out) low until the ring receiver is running, then high.
4. Set up the PSRAM if you use it.

Chip 0 also:

5. Set GPIO26, 27 and 38 (resets) and GPIO32–37 (SWD) to inputs with pulls disabled, and their output values at 0.
6. Read the CC pins, and decide whether USB-A may be used.
7. Send a discovery message round the ring, and check that all four chips answer.

Chip 1 also:

8. Keep GPIO6 low until chip 0 allows USB-A power.

Safe SYNC pulse:

```c
gpio_init(PIN_SYNC);              // input, output value 0
gpio_disable_pulls(PIN_SYNC);     // the board has its own pull-up

gpio_set_dir(PIN_SYNC, GPIO_OUT); // pull low
busy_wait_us(1);
gpio_set_dir(PIN_SYNC, GPIO_IN);  // release
```

---

## 13. First power-up and testing

Do these in order on a new board.

1. **Before power:** check the orientation of C5 (tantalum, stripe towards the board edge with the USB ports) and measure 5V and 3V3 to GND for shorts.
2. **Power** from a current-limited 5 V supply through USB-C. Check 3.3 V on J6, then 1.1 V at each chip (C102, C202, C302 and C402).
3. **Clock:** check for 12 MHz at each XIN series resistor (R16–R19).
4. **Chip 0:** BOOT + RESET, and check that the USB drive appears. This also proves that the external clock works.
5. **Chips 1–3:** connect a debug probe to each SWD connector in turn.
6. **Reset:** the button restarts all four. Chip 0 can restart each target alone.
7. **IO:** drive each pin high in turn and check that only its own LED lights. Test D42 and D43 as plain GPIO.
8. **ADC:** test 0 V, 1.65 V and 3.3 V on each A pin.
9. **PSRAM:** write and read back all 8 MB on each chip, cold and warm.
10. **Ring:** pattern test on each link at 12.5 MHz, then faster. Record the limit for each link. L12 has the longest traces and the largest skew.
11. **READY and SYNC:** check that READY pauses the sender without data loss, and that all chips see SYNC.
12. **RGB LEDs:** all eight, all colours.
13. **USB-A:** turn on the port, connect a device, then test the fault signal with an overload.
14. **CC sensing:** compare 0.5 A, 1.5 A and 3 A sources.
15. **Heat:** check the buck converter and the chips with every LED on and 500 mA drawn from the 3V3 pin.

---

## 14. Differences from the original spec

| Topic | Spec | Board |
|---|---|---|
| Versions | Base and DLX | One version, PSRAM always fitted |
| Chip placement | Four in a row | 2 × 2 window |
| SWD connectors | 2.54 mm pin headers | JST SH, Raspberry Pi debug pinout, 100 Ω in series |
| ICSP header | Fitted | Removed |
| PWM channels | All different within a chip | D42 and D43 share channel 5A |
| Ring length match | Within about 5 mm | 5 to 21 mm |
| Host USB pair | 90 Ω | Not impedance controlled |
| Start-up | Chip 0 releases the others | All chips start on their own, unless chip 0 holds them |
| Spare pins on chips 2 and 3 | Not specified | Not brought out |

---

## 15. Known limits

- The board is untested in hardware, including the ring's maximum speed.
- There is no firmware yet: no ring driver, no flashing tool, and no Arduino board definition.
- There is no ID pin, so each chip must be told its number.
- The ring is one-way and has no bypass. If one chip stops, traffic that passes through it stops too.
- Chip 0 has no spare GPIO.
- D42 and D43 cannot have different hardware PWM signals.
- There is no reverse protection on the 5V and 3V3 pins.
- The fuse protects the 5 V rail as a whole. The 5V header pins have no limit of their own.

---

## Appendix A. Full GPIO map

"Ring out" and "ring in" give the electrical direction for that chip. READY runs against the data, so it is an input on the chip that sends the data.

| GPIO | Chip 0 | Chip 1 | Chip 2 | Chip 3 |
|---|---|---|---|---|
| 0 | D1 | D18 | D32 | D50 |
| 1 | D0 | D19 | D33 | D53 |
| 2 | D2 | D20 | D34 | D52 |
| 3 | D3 | D21 | D35 | D51 |
| 4 | D4 | D16 | D36 | D44 |
| 5 | D5 | D17 | D37 | D45 |
| 6 | D6 | USB-A power enable | D38 | D46 |
| 7 | D7 | USB-A fault (active low) | D39 | D47 |
| 8 | D8 | D14 | D40 | D48 |
| 9 | D9 | D15 | D41 | D49 |
| 10 | LED bar data | Spare, TP29 | D42 | not connected |
| 11 | Process LED | Process LED | Process LED | Process LED |
| 12 | Ring out: D0 (L01) | Ring out: D0 (L12) | Ring out: D0 (L23) | Ring out: D0 (L30) |
| 13 | Ring out: D1 (L01) | Ring out: D1 (L12) | Ring out: D1 (L23) | Ring out: D1 (L30) |
| 14 | Ring out: D2 (L01) | Ring out: D2 (L12) | Ring out: D2 (L23) | Ring out: D2 (L30) |
| 15 | Ring out: D3 (L01) | Ring out: D3 (L12) | Ring out: D3 (L23) | Ring out: D3 (L30) |
| 16 | Ring out: CLK (L01) | Ring out: CLK (L12) | Ring out: CLK (L23) | Ring out: CLK (L30) |
| 17 | Ring in: READY (L01) | Ring in: READY (L12) | Ring in: READY (L23) | Ring in: READY (L30) |
| 18 | SYNC | SYNC | SYNC | SYNC |
| 19 | PSRAM chip select | PSRAM chip select | PSRAM chip select | PSRAM chip select |
| 20 | Ring in: D0 (L30) | Ring in: D0 (L01) | Ring in: D0 (L12) | Ring in: D0 (L23) |
| 21 | Ring in: D1 (L30) | Ring in: D1 (L01) | Ring in: D1 (L12) | Ring in: D1 (L23) |
| 22 | Ring in: D2 (L30) | Ring in: D2 (L01) | Ring in: D2 (L12) | Ring in: D2 (L23) |
| 23 | Ring in: D3 (L30) | Ring in: D3 (L01) | Ring in: D3 (L12) | Ring in: D3 (L23) |
| 24 | Ring in: CLK (L30) | Ring in: CLK (L01) | Ring in: CLK (L12) | Ring in: CLK (L23) |
| 25 | Ring out: READY (L30) | Ring out: READY (L01) | Ring out: READY (L12) | Ring out: READY (L23) |
| 26 | Chip 1 reset | D22 | D43 | not connected |
| 27 | Chip 2 reset | D23 | not connected | not connected |
| 28 | D12 | D24 | not connected | not connected |
| 29 | D10 | D25 | not connected | not connected |
| 30 | D13 | D26 | not connected | not connected |
| 31 | D11 | D27 | not connected | not connected |
| 32 | Chip 1 SWCLK | D28 | not connected | not connected |
| 33 | Chip 1 SWDIO | D29 | not connected | not connected |
| 34 | Chip 2 SWCLK | D30 | not connected | not connected |
| 35 | Chip 2 SWDIO | D31 | not connected | not connected |
| 36 | Chip 3 SWCLK | Spare, TP30 | not connected | not connected |
| 37 | Chip 3 SWDIO | Spare, TP31 | not connected | not connected |
| 38 | Chip 3 reset | Spare, TP32 | not connected | not connected |
| 39 | User LED | Spare, TP33 | not connected | not connected |
| 40 | A0 | Spare, TP34 | A8 | A12 |
| 41 | A1 | Spare, TP35 | A9 | A13 |
| 42 | A2 | Spare, TP36 | A10 | A14 |
| 43 | A3 | Spare, TP37 | A11 | A15 |
| 44 | A4 | Spare, TP38 | not connected | not connected |
| 45 | A5 | Spare, TP39 | not connected | not connected |
| 46 | CC1 sense | A6 | not connected | not connected |
| 47 | CC2 sense | A7 | not connected | not connected |

All 48 GPIOs of every chip are listed. "Not connected" means that no usable pad is available.

## Appendix B. Test pads

All pads are on the back, 1 mm across. Distances are in mm, measured with the board seen **from the top**, USB on the left. When you look at the back, left and right are swapped.

| Pad | Signal | From left edge | From top edge |
|---|---|---|---|
| TP1 | L01_D0 | 35.6 | 18.2 |
| TP2 | L01_D1 | 33.4 | 18.2 |
| TP3 | L01_D2 | 35.6 | 20.3 |
| TP4 | L01_D3 | 33.4 | 20.3 |
| TP5 | L01_CLK | 35.6 | 22.4 |
| TP6 | L01_READY | 33.4 | 22.4 |
| TP7 | L12_D0 | 31.3 | 34.2 |
| TP8 | L12_D1 | 29.2 | 34.2 |
| TP9 | L12_D2 | 31.3 | 36.3 |
| TP10 | L12_D3 | 29.2 | 36.3 |
| TP11 | L12_CLK | 31.3 | 38.4 |
| TP12 | L12_READY | 29.2 | 38.4 |
| TP13 | L23_D0 | 35.6 | 34.2 |
| TP14 | L23_D1 | 33.4 | 34.2 |
| TP15 | L23_D2 | 35.6 | 36.3 |
| TP16 | L23_D3 | 33.4 | 36.3 |
| TP17 | L23_CLK | 35.6 | 38.4 |
| TP18 | L23_READY | 33.4 | 38.4 |
| TP19 | L30_D0 | 31.3 | 18.2 |
| TP20 | L30_D1 | 29.2 | 18.2 |
| TP21 | L30_D2 | 31.3 | 20.3 |
| TP22 | L30_D3 | 29.2 | 20.3 |
| TP23 | L30_CLK | 31.3 | 22.4 |
| TP24 | L30_READY | 29.2 | 22.4 |
| TP25 | SYNC | 50.4 | 40.0 |
| TP26 | BOOTSEL1 | 53.1 | 13.8 |
| TP27 | BOOTSEL2 | 40.1 | 29.8 |
| TP28 | BOOTSEL3 | 53.1 | 29.8 |
| TP29 | Chip 1 GPIO10 | 65.9 | 14.2 |
| TP30 | Chip 1 GPIO36 | 65.9 | 16.3 |
| TP31 | Chip 1 GPIO37 | 65.9 | 18.4 |
| TP32 | Chip 1 GPIO38 | 65.9 | 20.5 |
| TP33 | Chip 1 GPIO39 | 65.9 | 22.6 |
| TP34 | Chip 1 GPIO40 | 65.9 | 24.7 |
| TP35 | Chip 1 GPIO41 | 68.0 | 14.2 |
| TP36 | Chip 1 GPIO42 | 68.0 | 16.3 |
| TP37 | Chip 1 GPIO43 | 68.0 | 18.4 |
| TP38 | Chip 1 GPIO44 | 68.0 | 20.5 |
| TP39 | Chip 1 GPIO45 | 68.0 | 22.6 |

The ring pads are on the receiving side of the 33 Ω resistors.

## Appendix C. Ring trace lengths

Copper track length in mm / number of vias, taken from the final board, both sides of the series resistor and including the branch to the test pad.

| Link | D0 | D1 | D2 | D3 | CLK | READY | Spread D0–D3, CLK | ≈ skew |
|---|---|---|---|---|---|---|---|---|
| L01 (chip 0 → 1) | 25 / 3 | 29 / 2 | 29 / 5 | 27 / 2 | 24 / 4 | 29 / 5 | 5 mm | 0.04 ns |
| L12 (chip 1 → 2) | 62 / 6 | 57 / 5 | 66 / 6 | 47 / 6 | 45 / 6 | 63 / 4 | 21 mm | 0.15 ns |
| L23 (chip 2 → 3) | 23 / 3 | 38 / 4 | 30 / 5 | 37 / 6 | 33 / 5 | 31 / 3 | 15 mm | 0.11 ns |
| L30 (chip 3 → 0) | 31 / 3 | 33 / 3 | 42 / 4 | 43 / 6 | 33 / 3 | 61 / 4 | 12 mm | 0.08 ns |

Skew assumes about 7 ps per mm. The height of the vias is not included. READY is not timing critical, so it is left out of the spread.

## Appendix D. Design files and references

| File | Content |
|---|---|
| [`quattro_schematic.pdf`](../boards/quattro/docs/quattro_schematic.pdf) | Full schematic |
| [`quattro_layers.pdf`](../boards/quattro/docs/quattro_layers.pdf) | The four copper layers |
| [`quattro_pcb-bottom.png`](../boards/quattro/docs/quattro_pcb-bottom.png) | Back of the board |
| [`quattro_placement.step`](../boards/quattro/docs/quattro_placement.step) | 3D model |
| [`quattro_bom.csv`](../boards/quattro/bom/quattro_bom.csv) | Parts list |
| [`fab/`](../boards/quattro/fab) | Gerbers and JLCPCB assembly files |
| [`quattro_spec.md`](quattro_spec.md) | Original plan |

**Layer stack:** top (parts, signals, ground fill) · inner 1 (solid ground) · inner 2 (3.3 V, a 5 V area and some signals) · bottom (small parts, signals, 3.3 V fill). Minimum track 0.127 mm, clearance 0.12 mm, via 0.45 mm with a 0.2 mm hole.

- [RP2350 datasheet](https://datasheets.raspberrypi.com/rp2350/rp2350-datasheet.pdf), which also covers the RP2354
- [TPS2553 datasheet](https://www.ti.com/lit/ds/symlink/tps2553.pdf) (USB-A power switch)
- [TLV62569 datasheet](https://www.ti.com/lit/ds/symlink/tlv62569.pdf) (3.3 V converter)
- [APS6404L datasheet](https://www.pjrc.com/store/APS6404L_3SQR.pdf) (PSRAM)
