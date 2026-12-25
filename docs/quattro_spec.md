# Bruto-Quattro — Hardware and System Specification (rev 0.1)

Four RP2354B microcontrollers on an Arduino Mega-format board, joined by a 4-bit unidirectional ring. 3.3 V logic only.
Tools: KiCad 10, Freerouting, Konnect EDA MCP. Fab/assembly: JLCPCB with LCSC parts.

This document reuses the cell designs and parts of `Bruto-DUO-Spec.md` ("DUO spec") and `Bruto-DUO-DLX-Addendum.md` ("DLX addendum"). Where this file says "as DUO", copy that circuit.

Status legend: **[V]** verified against a source while writing, **[C]** to be confirmed by whoever executes the step.

---

## 1. Requirements (from the owner)

| # | Requirement |
|---|---|
| Q1 | 4 × RP2354B ("chip 0" … "chip 3"), internal 2 MB flash each. |
| Q2 | Arduino Mega header layout: D0–D53, A0–A15, power header. Mega pin names only (no Giga extras). Not for 5 V shields. |
| Q3 | Chip 0 owns the UNO subset (D0–D13, A0–A5). Chips 1–3 share the rest. |
| Q4 | Ring interconnect, 6 wires per link: TX on GPIO12–17 (HSTX block), RX on GPIO20–25 (PIO). Sixth wire is a reverse READY line (agreed change from FRAME/VALID). Plus one shared SYNC line. 13 pins per chip. |
| Q5 | One shared 12 MHz clock source for all four chips. |
| Q6 | Chip 0 can program chips 1–3 over SWD. Every chip's SWD is also on its own internal pin header so each can be worked on alone. |
| Q7 | Both software models supported: one program on chip 0 using remote IO, or four independent programs exchanging data. |
| Q8 | 8 × XL-1010RGBC-2812B: one "process" LED beside each MCU (system use only, not user-programmable) and a 4-LED bar between the USB-C and USB-A connectors. |
| Q9 | RESET and BOOT buttons above and below the LED bar. |
| Q10 | USB-C only for power, up to 5 V 3 A. USB-A host port. |
| Q11 | Indicator LED on every D and A pin with MOSFET buffers on the back (as DUO). |
| Q12 | PSRAM footprint per chip (8 MB, APS6404L-3SQR-ZR). Not fitted on the base build; fitted on the DLX build. |
| Q13 | Link speed is not critical for revision 1; hardware must leave room to fix protocol issues in software. |

---

## 2. Key decisions

1. **4-layer PCB.** Four QFN-80s, four clocked links and about 70 indicator cells do not fit on two layers.
2. **3.3 V from a buck converter**, not an LDO. Estimated 3.3 V load is around 1 A with external loads.
3. **One 12 MHz oscillator and a 1:4 clock buffer**; no crystals. Each buffer output goes point-to-point to one XIN.
4. **Chips sit in a row, chip 0 at the USB end**, in ring order. The return link (chip 3 → chip 0) is the long one.
5. **Sixth link wire is plain GPIO at both ends** (GPIO17 at the sender, GPIO25 at the receiver). Its direction is therefore a software choice: READY (reverse) by default, FRAME (forward) still possible.
6. **Chip 0 has separate SWCLK, SWDIO and reset lines for each target**, through series resistors, so an external probe on any chip's header overrides chip 0 without disturbing the others. This uses every one of chip 0's 48 GPIOs.
7. **USB-A host runs from chip 1's own USB port.** Chip 0's USB port is the Type-C device port.
8. **Chip 0 reads the USB-C CC lines with its two spare ADC inputs** to learn how much current the source offers (0.5 / 1.5 / 3 A) before enabling the host port or bright LEDs.
9. **RGB LEDs run from 5 V with a 5 V buffer on each data line** (5 lines). The 1010 part is listed for 4.5–5.5 V supply.
10. **PSRAM chip-select is GPIO19 on every chip**, kept free for that purpose.
11. **The Pico-2-style user LED on GPIO25 is not possible here** (GPIO25 is in the RX block). Chip 0's user LED is on GPIO39.

### What software can and cannot fix later

| Software-fixable in rev 1 | Fixed by the PCB |
|---|---|
| Link speed, SDR/DDR, clock polarity | Which pins form each link |
| Framing, headers, CRC, flow-control scheme | Ring direction and order (0→1→2→3→0) |
| HSTX or PIO as the transmitter (same pins) | Series-resistor positions (values can be changed by rework) |
| Sixth wire as READY or FRAME | Shared clock and SYNC wiring |
| Flashing sequence and protocol | SWD/reset wiring from chip 0 |

To keep this true, every link wire gets a series resistor and a test pad (§5.2).

---

## 3. Pin maps

### 3.1 Common to all four chips

| GPIO | Function | Notes |
|---|---|---|
| 11 | Process LED data | Via 5 V buffer. System firmware only. |
| 12–15 | Ring TX DATA[3:0] | To next chip's GPIO20–23 |
| 16 | Ring TX CLK | To next chip's GPIO24 |
| 17 | Ring TX-side READY (input) | From next chip's GPIO25 |
| 18 | SYNC | Shared open-drain line, all four chips |
| 19 | PSRAM chip select | Used only on DLX builds; 10 kΩ pull-up |
| 20–23 | Ring RX DATA[3:0] | From previous chip's GPIO12–15 |
| 24 | Ring RX CLK | From previous chip's GPIO16 |
| 25 | Ring RX-side READY (output) | To previous chip's GPIO17 |

Ring order: chip 0 → chip 1 → chip 2 → chip 3 → chip 0.

### 3.2 Chip 0 — UNO zone, USB-C device, programmer

| Header pin | GPIO | Function | | Header pin | GPIO | Function |
|---|---|---|---|---|---|---|
| D0 (RX0) | 1 | UART0 RX | | D10 (SS) | 29 | SPI1 CSn |
| D1 (TX0) | 0 | UART0 TX | | D11 (MOSI) | 31 | SPI1 TX |
| D2 | 2 | | | D12 (MISO) | 28 | SPI1 RX |
| D3 | 3 | | | D13 (SCK) | 30 | SPI1 SCK |
| D4 | 4 | | | A0 | 40 | ADC0 |
| D5 | 5 | | | A1 | 41 | ADC1 |
| D6 | 6 | | | A2 | 42 | ADC2 |
| D7 | 7 | | | A3 | 43 | ADC3 |
| D8 | 8 | | | A4 | 44 | ADC4, I2C0 SDA |
| D9 | 9 | | | A5 | 45 | ADC5, I2C0 SCL |

| On-board function | GPIO |
|---|---|
| LED bar data (4 LEDs chained) | 10 |
| Chip 1 SWCLK / SWDIO | 32 / 33 |
| Chip 2 SWCLK / SWDIO | 34 / 35 |
| Chip 3 SWCLK / SWDIO | 36 / 37 |
| Chip 1 / 2 / 3 reset (RUN) | 26 / 27 / 38 |
| User LED | 39 |
| USB-C CC1 / CC2 sense | 46 (ADC6) / 47 (ADC7) |

Spare GPIOs on chip 0: none.

### 3.3 Chip 1 — communication header, D22–D31, USB-A host

| Header pin | GPIO | Function |
|---|---|---|
| D14 (TX3) | 8 | PIO UART TX (third serial port) |
| D15 (RX3) | 9 | PIO UART RX |
| D16 (TX2) | 4 | UART1 TX |
| D17 (RX2) | 5 | UART1 RX |
| D18 (TX1) | 0 | UART0 TX |
| D19 (RX1) | 1 | UART0 RX |
| D20 (SDA) | 2 | I2C1 SDA, 4.7 kΩ pull-up; also the SDA pin beside AREF |
| D21 (SCL) | 3 | I2C1 SCL, 4.7 kΩ pull-up; also the SCL pin beside AREF |
| D22–D31 | 26–35 | in order |
| A6 | 46 | ADC6 |
| A7 | 47 | ADC7 |
| Host VBUS enable | 6 | |
| Host VBUS fault | 7 | |

Spare: GPIO10, 36–39, 40–45 (bring to test pads).

### 3.4 Chip 2 — D32–D43, A8–A11

| Header pin | GPIO |
|---|---|
| D32–D42 | 0–10 in order |
| D43 | 26 |
| A8–A11 | 40–43 (ADC0–3) |

Spare: GPIO27–39, 44–47.

### 3.5 Chip 3 — D44–D53 (Mega SPI), A12–A15

| Header pin | GPIO | Function |
|---|---|---|
| D44–D49 | 4–9 in order | |
| D50 (MISO) | 0 | SPI0 RX |
| D51 (MOSI) | 3 | SPI0 TX |
| D52 (SCK) | 2 | SPI0 SCK |
| D53 (SS) | 1 | SPI0 CSn |
| A12–A15 | 40–43 (ADC0–3) | |

Spare: GPIO10, 26–39, 44–47.

All header pins on a given chip have distinct PWM slice/channel assignments.
ICSP 2×3 header: fitted, SPI lines from chip 3 (D50–D52) as on a Mega, RESET to the global reset net, pin 2 to 5 V (see open item O3).

---

## 4. Power

- **Input:** USB-C, 16-pin receptacle (as DUO), 5.1 kΩ on CC1 and CC2. CC1 and CC2 each go through 10 kΩ + 100 nF to chip 0 GPIO46/47 for source-capability sensing.
- **Protection:** resettable fuse about 2.5–3 A hold, then `VBUS_F`. VBUS path sized for 3 A (wide pour, not a thin track).
- **3V3:** synchronous buck, 5 V in, ≥ 2 A out, with its inductor and 2 × 22 µF output capacitors. Place near the USB end.
- **Core 1.1 V:** each chip uses its own on-chip regulator with its own inductor and capacitors, exactly as DUO (four copies).
- **Host port:** `VBUS_F` → current-limited load switch (limit about 1 A) → USB-A VBUS, ≥ 100 µF on the port. Enable and fault to chip 1. Default off.
- **Power LED:** blue, as DUO.

| Rail | Load | Estimate |
|---|---|---|
| 3V3 | 4 MCUs | 250–400 mA |
| 3V3 | 70 indicators + user LED | ~95 mA |
| 3V3 | 4 PSRAM (DLX) | ~60 mA |
| 3V3 | Header 3V3 pin budget | 500 mA |
| 5V | Buck input for all of the above | ~0.8 A |
| 5V | 8 RGB LEDs (5 mA per colour) | ~120 mA |
| 5V | USB-A host | up to 1 A |
| 5V | Header 5V pins | remainder, source permitting |

Firmware rule: chip 0 measures CC at start-up; on a 0.5 A source it keeps the host port off unless told otherwise.

---

## 5. Schematic blocks

Suggested sheets: `power`, `clock`, `mcu0`…`mcu3` (one hierarchical MCU sheet instantiated four times plus per-chip IO), `ring`, `swd_reset`, `usb`, `headers_indicators`, `rgb`.

### 5.1 Clock (`clock`)
- 12 MHz 3.3 V CMOS oscillator → 1:4 low-skew clock buffer → 33 Ω series at each output → XIN of each chip. XOUT of every chip unconnected.
- Four traces of similar length, each point-to-point, on one layer over ground.
- Confirm in the RP2350 datasheet the required level and firmware setting for an externally driven XIN **[C]**.

### 5.2 Ring (`ring`)
Per link (four identical copies):

| Wire | From | To | Parts |
|---|---|---|---|
| DATA0–3 | sender GPIO12–15 | receiver GPIO20–23 | 33 Ω series at sender |
| CLK | sender GPIO16 | receiver GPIO24 | 33 Ω series at sender |
| READY | receiver GPIO25 | sender GPIO17 | 33 Ω series at receiver; 10 kΩ pull-down |

- Test pad on every link wire (24 pads) and on SYNC.
- SYNC: GPIO18 of all four chips tied together, 2.2 kΩ pull-up to 3V3. Driven open-drain only.

### 5.3 SWD and reset (`swd_reset`)
- Each chip: 3-pin 2.54 mm header (SWCLK / GND / SWDIO), four headers total.
- Chip 0 GPIO32–37 → 470 Ω each → SWCLK/SWDIO of chips 1–3. Chip 0 keeps these pins high-impedance unless it is actively programming.
- Reset net: each chip's RUN has a 10 kΩ pull-up. The RESET button and the header RESET pin form a global `nRESET` net, connected to each RUN through a small Schottky diode (button pulls all four low).
- Chip 0 GPIO26/27/38 → 470 Ω → RUN of chips 1/2/3 (drive low or float only).
- BOOT button: chip 0 QSPI_SS through 1 kΩ (as DUO). Chips 1–3: BOOTSEL test pad only.

### 5.4 MCU sheet (×4)
- RP2354B with the DUO power/decoupling section. No crystal parts.
- PSRAM footprint (USON-8 3×2) on the QSPI bus, chip select from GPIO19, 10 kΩ pull-up, 100 nF. Wiring as in the DLX addendum §A3.2 but with GPIO19. Not fitted on base builds.
- Process LED: GPIO11 → 74AHCT1G125 (5 V) → 33 Ω → LED DIN. 100 nF at the LED.

### 5.5 USB (`usb`)
- USB-C device to chip 0: as DUO (ESD, 27 Ω series).
- USB-A host to chip 1: ESD array, 27 Ω series at chip 1, routed as a 90 Ω pair on the 4-layer stack.

### 5.6 Headers and indicators
- Indicator cell exactly as DUO §4.4. 54 digital (yellow-green), 16 analog (yellow).
- Mega power header as DUO §3.3 (IOREF = 3V3, VIN not connected, 5V = `VBUS_F`). AREF not connected.
- Double-row header: its two 5 V pins to `VBUS_F`, its two GND pins to GND.

### 5.7 RGB (`rgb`)
- LED bar: chip 0 GPIO10 → 74AHCT1G125 → 33 Ω → 4 LEDs chained. Placed in a tight row between USB-C and USB-A, RESET button above, BOOT button below.
- Process LEDs: see §5.4.

---

## 6. Bill of materials (main items)

| Item | Qty | Part | LCSC | Status |
|---|---|---|---|---|
| MCU | 4 | RP2354B, QFN-80 | C39843328 | [V] |
| Core inductor | 4 | Abracon AOTA-B201610S3R3-101-T | C42411119 | [V] |
| PSRAM (DLX only) | 4 | APS6404L-3SQR-ZR, USON-8 | C3040877 | [V] number; check stock |
| RGB LED | 8 | XINGLIGHT XL-1010RGBC-2812B, 1×1 mm | C5349953 | [V] |
| 5 V buffer | 5 | SN74AHCT1G125DBVR | C7484 | [V] |
| USB-C | 1 | TYPE-C-31-M-12 | C165948 | [V] |
| LED digital + user | 55 | XL-TD1608SYGC | C965852 | [V] |
| LED analog | 16 | XL-TD1608UYC | C965850 | [V] |
| LED power | 1 | XL-TD1608UBC | C965853 | [V] |
| Indicator FET | 35 | Dual N-MOS, SOT-363 (2N7002DW type) | — | [C] |
| Oscillator | 1 | 12 MHz, 3.3 V CMOS, ≤ ±50 ppm, 3225 or 2520 | — | [C] |
| Clock buffer | 1 | 1:4 LVCMOS fan-out buffer | — | [C] |
| Buck converter | 1 | 5 V in, 3.3 V, ≥ 2 A, with inductor | — | [C] |
| Host load switch | 1 | 5 V, ~1 A limit, enable + fault | — | [C] |
| USB-A receptacle | 1 | Right-angle, through-hole or SMD | — | [C] |
| USB ESD | 2 | USBLC6-2SC6 | C7519 | [C] |
| Fuse | 1 | Resettable, 2.5–3 A hold | — | [C] |
| Schottky diodes | 4 | Small-signal, for the reset net | — | [C] |
| Buttons | 2 | As DUO | C318884 | [C] |
| Headers | 1 set | Mega female set incl. 2×18, ICSP 2×3, 4 × 1×3 SWD | — | [C] |
| Passives | — | As DUO cells × counts in §5 | JLC basic | [C] |

The 1×1 mm RGB LED needs machine placement and a fine paste aperture; confirm JLCPCB accepts it for standard assembly **[C]**.

---

## 7. Mechanical and layout

- **Outline and headers:** KiCad Arduino Mega 2560 template/footprint is ground truth **[C]**. Cross-check (mils, origin bottom-left, USB edge left): board 4000 × 2100; top row y = 2000 with headers at x = 740–1640, 1800–2500, 2700–3400; bottom row y = 100 with headers at x = 1100–1800, 2000–2700, 2900–3600; double row at x = 3700 and 3800.
- **Stack-up:** 4 layers, 1.6 mm. L1 parts + signals, L2 solid ground, L3 power (3V3 plane, 5 V areas) and a few signals, L4 indicator FETs + signals.
- **Placement, left to right:** USB-C, LED bar with buttons, USB-A on the left edge; buck and oscillator/buffer next; then chip 0, chip 1, chip 2, chip 3 in a row. Each chip's process LED and SWD header beside it. Clock buffer as central to the four chips as the row allows.
- **Ring routing:** each link's five forward wires routed together, same layer, over unbroken ground, lengths within about 5 mm of each other. Return link (chip 3 → chip 0) on L4 or L3 with ground on the adjacent layer; no splits underneath.
- **Clock routing:** before everything else; no vias if possible; keep away from the buck inductor and ring links.
- **Core regulators:** four copies of the reference layout, untouched.
- **Indicators:** LEDs on top beside their pins; for the double-row header, one LED column on each side. FET cells on L4 under the pins.
- **Routing order:** clock → four core-regulator areas → USB pairs → ring links → SWD/reset → lock all of these → Freerouting for header IO and indicator nets → pours, stitching, DRC.
- **Silkscreen:** Mega pin name, owning chip number and GPIO at each header pin; chip number at each MCU, process LED and SWD header; "3V3 LOGIC".

---

## 8. Software and firmware plan

### 8.1 Roles
- **Chip 0:** USB device, system manager, programmer for chips 1–3, UNO-zone IO.
- **Chips 1–3:** IO for their header zones, compute nodes. Chip 1 also USB host.
- Any chip may run Arm or RISC-V cores; the choice travels with its firmware image.

### 8.2 Flashing scheme
1. PC tool talks to chip 0's resident "manager" firmware over USB.
2. For each of chips 1, 2, 3 in order: chip 0 holds the target in reset, attaches over SWD, loads a small programming routine into the target's RAM, writes and verifies the image in the target's internal flash, releases reset.
3. Chip 0 last: the tool asks chip 0 to reboot into its USB boot mode and writes chip 0's image the standard way.
4. Recovery: BOOT + RESET always brings chip 0 up in USB boot mode from ROM. Any chip can also be programmed directly from its SWD header.

Bundle format: one file holding four images plus a manifest (target chip, core type, checksum).

### 8.3 Start-up sequence
Chip 0 boots → reads CC current limit → releases chips 1–3 → all chips start their ring receivers → chip 0 sends a discovery token round the ring → each chip reports ID and firmware version → process LEDs show state (e.g. red = no ring, amber = ring up, green = application running).

### 8.4 Ring protocol, version 0 (deliberately simple)
- Start slow: 12.5 MHz nibble clock, PIO transmit and receive, no forwarding shortcuts. Raise speed and move TX to HSTX only after error counters stay at zero.
- Packet: header word (destination, source, type, length) + payload words + CRC word. Idle pattern between packets.
- A node consumes packets addressed to it and forwards the rest; the sender removes anything that comes all the way round.
- READY low from the next node pauses transmission at a word boundary.
- SYNC: any chip may pulse it; used for a common time zero (aligned ADC sampling, timers).

### 8.5 Two programming models
- **Single program:** the sketch runs on chip 0. Pins D14–D53 and A6–A15 are reached through remote calls over the ring; chips 1–3 run a standard IO-server firmware. Remote pin operations take microseconds, not nanoseconds; time-critical pins should be on chip 0 or handled by a local routine on the owning chip.
- **Four programs:** each chip runs its own code and exchanges data blocks through a ring messaging library.
- Process LEDs are driven only by the system layer in both models.

---

## 9. Work packages

| WP | Task | Acceptance |
|---|---|---|
| 0 | Bench-test the link on two Pico 2 boards: PIO TX/RX, then HSTX TX, with READY | Error-free transfer at 12.5 MHz; highest clean rate recorded |
| 1 | Schematic per §5 using one reusable MCU sheet | ERC clean; every row of §3 matches a net; owner sign-off |
| 2 | Resolve all [C] parts; BOM with LCSC numbers; base and DLX variants | Every line in stock |
| 3 | Outline, headers, placement per §7 | Mega coordinates verified; owner sign-off on placement |
| 4 | Critical routing and lock | DRC clean on locked nets |
| 5 | Freerouting pass, pours, stitching | Zero DRC errors, zero unconnected |
| 6 | Fab outputs, both variants | JLC preview correct for QFN, 1010 LEDs, inductor polarity |
| 7 | Manager firmware + PC flashing tool | Flash 1→2→3→0 from one bundle |
| 8 | Ring library, IO-server firmware, Arduino board definitions | Remote digitalWrite/analogRead across all zones |
| 9 | Bring-up | §10 |

---

## 10. Bring-up checklist

1. Current-limited 5 V: 3V3 present, four 1.1 V rails present.
2. 12 MHz present and clean at all four XIN pins.
3. Chip 0 enumerates in USB boot mode. Each chip answers on its own SWD header.
4. Chip 0 programs chips 1–3 over SWD; external probe on a header still works while chip 0 is idle.
5. Global reset resets all four; chip 0 can reset each target alone.
6. Each link passes a pattern test at 12.5 MHz, then step up; record the limit per link, noting the return link.
7. READY stops and restarts the sender without loss. SYNC seen by all chips.
8. Every indicator follows its pin, no neighbours.
9. All 8 RGB LEDs. Host port powers a device and enumerates it; fault flag works.
10. CC sensing reports correctly on 0.5 A, 1.5 A and 3 A sources.
11. Temperature of buck and MCUs with all indicators on and 500 mA on the 3V3 pin.

---

## 11. Open items (defaults chosen; owner can override)

| # | Item | Default |
|---|---|---|
| O1 | Board name | Bruto-Quattro |
| O2 | Chip order along the board | 0-1-2-3. Alternative 0-1-3-2 shortens the longest link but swaps which chip sits nearest the right-hand headers |
| O3 | ICSP header pin 2 | 5 V as on a Mega. A shield powered from it may drive 5 V into chip 3's SPI pins; 3V3 is the cautious alternative |
| O4 | Chip 0 has no spare GPIO | Accepted. Dropping the CC sense or user LED frees pins |
| O5 | BOOTSEL for chips 1–3 | Test pads only |
| O6 | Third serial port on D14/D15 | PIO UART (chip 1 has two hardware UARTs) |
| O7 | Fallback crystal footprints | None |

---

## 12. References

- RP2354B on LCSC: https://www.lcsc.com/product-detail/C39843328.html
- XL-1010RGBC-2812B on LCSC: https://www.lcsc.com/product-detail/C5349953.html
- APS6404L-3SQR-ZR on LCSC: https://www.lcsc.com/product-detail/C3040877.html
- HSTX overview: https://www.cnx-software.com/2024/08/15/raspberry-pi-rp2350-hstx-high-speed-serial-transmit-interface/
- Raspberry Pi RP2350 datasheet and hardware design guide: https://pip.raspberrypi.com/categories/1214-rp2350
- Arduino GIGA R1 (form-factor reference): https://store.arduino.cc/en-mt/products/giga-r1-wifi