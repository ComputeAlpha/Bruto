# Bruto-DUO — Hardware Design Specification (rev 0.1)

RP2354B development board in the Arduino UNO R3 form factor. 3.3 V logic only.
Target tools: KiCad 10, Freerouting, Konnect EDA MCP. Fab/assembly: JLCPCB, parts from LCSC (shipped to India).

Status legend used below: **[V]** verified against a source during this spec, **[C]** to be confirmed by whoever executes the step (library name, stock, pin number).

---

## 1. Fixed requirements (from the owner)

| # | Requirement |
|---|---|
| R1 | MCU: RP2354B (QFN-80, 2 MB internal flash). A4 stepping preferred, A2 acceptable. |
| R2 | UNO R3 header layout and board outline: D0–D13 (14 digital), A0–A5, power header, plus dedicated SDA/SCL. **Not** compatible with 5 V shields. |
| R3 | Every D and A pin has an indicator LED driven through an N-MOSFET buffer. Green (yellow-green) for digital, yellow for analog. |
| R4 | USER LED on GPIO25 (same as Pico 2). |
| R5 | One USB-C connector wired directly to the MCU's USB pins. No other power input. On-board regulation from 5 V. |
| R6 | 4 × WS2812B-2020 (XINGLIGHT) on one MCU pin. |
| R7 | 2-layer PCB. Back side may carry indicator MOSFETs and small MCU support parts. |
| R8 | RESET and BOOTSEL buttons, 3-pin SWD header. |
| R9 | Blue power LED near the USB-C connector. |

---

## 2. Design decisions and why

1. **Core supply uses the on-chip switching regulator**, exactly as in Raspberry Pi's "Minimal" RP2350B reference design. The reference design is itself 2-layer, so it fits R7. Copy its power section and local layout verbatim; do not improvise here.
2. **3.3 V regulator is a SOT-223 "1117" footprint**, not a SOT-23-5 part. Worst case this LDO drops 1.7 V at ~300 mA (≈0.5 W), which is too much for SOT-23-5 on a 2-layer board.
3. **WS2812 data goes through a 5 V-powered 74AHCT1G125 buffer.** The LEDs run from 5 V and this LED family specifies VIH = 0.7 × VDD (3.5 V), so a raw 3.3 V GPIO is out of spec.
4. **SPI on D10–D13 uses GPIO12–15 (SPI1), not GPIO16–19 (SPI0).** GPIO16–19 share PWM slices 0 and 1 with GPIO0–3, which would make D3 and D11 the same PWM channel. With GPIO12–15 every D pin has its own PWM slice/channel.
5. **Indicators are powered from 3V3 at about 1.3 mA each.** The chosen LEDs are 150 mcd narrow-angle parts; full current would be glaring and would waste LDO budget.
6. **Analog pins are 3.3 V max.** Treat A0–A5 (ADC-capable pads) as not 5 V tolerant. Digital-only GPIOs are 5 V tolerant only while IOVDD is powered; the silkscreen should still say 3V3 only.
7. **Stepping note.** A2 silicon has erratum E9: a floating input can sit near 2 V unless pulled down with ≤ 8.2 kΩ. With the 1 MΩ gate pull-downs used here, an A2 board may show dim/ON indicators on unconnected input pins. This is cosmetic. A4 does not have the issue. RP2354 was introduced together with A4, so A2 RP2354 stock is unlikely; check the package marking at assembly.

---

## 3. Pin map

### 3.1 UNO headers → RP2354B GPIO

| UNO pin | GPIO | Primary function | Other useful functions | PWM slice |
|---|---|---|---|---|
| D0 (RX) | GPIO1 | UART0 RX | I2C0 SCL, SPI0 CSn | 0B |
| D1 (TX) | GPIO0 | UART0 TX | I2C0 SDA, SPI0 RX | 0A |
| D2 | GPIO2 | GPIO | I2C1 SDA, SPI0 SCK | 1A |
| D3 | GPIO3 | GPIO / PWM | I2C1 SCL, SPI0 TX | 1B |
| D4 | GPIO4 | GPIO | UART1 TX, I2C0 SDA | 2A |
| D5 | GPIO5 | GPIO / PWM | UART1 RX, I2C0 SCL | 2B |
| D6 | GPIO6 | GPIO / PWM | I2C1 SDA | 3A |
| D7 | GPIO7 | GPIO | I2C1 SCL | 3B |
| D8 | GPIO8 | GPIO | UART1 TX, I2C0 SDA | 4A |
| D9 | GPIO9 | GPIO / PWM | UART1 RX, I2C0 SCL | 4B |
| D10 (SS) | GPIO13 | SPI1 CSn | UART0 RX | 6B |
| D11 (MOSI) | GPIO15 | SPI1 TX | — | 7B |
| D12 (MISO) | GPIO12 | SPI1 RX | UART0 TX | 6A |
| D13 (SCK) | GPIO14 | SPI1 SCK | — | 7A |
| A0 | GPIO40 | ADC0 | UART1 TX | 8A |
| A1 | GPIO41 | ADC1 | UART1 RX | 8B |
| A2 | GPIO42 | ADC2 | I2C1 SDA | 9A |
| A3 | GPIO43 | ADC3 | I2C1 SCL | 9B |
| A4 | GPIO44 | ADC4 | I2C0 SDA (UNO-style) | 10A |
| A5 | GPIO45 | ADC5 | I2C0 SCL (UNO-style) | 10B |
| SDA (dedicated) | GPIO20 | I2C0 SDA | — | — |
| SCL (dedicated) | GPIO21 | I2C0 SCL | — | — |

Note: D0 = GPIO1 and D1 = GPIO0 (crossed) so that D0 is RX and D1 is TX as on an UNO.
The dedicated SDA/SCL and A4/A5 are both I2C0 pin options; firmware selects one pair at a time.

### 3.2 On-board functions

| Function | GPIO / pin | Notes |
|---|---|---|
| USER LED | GPIO25 | Same as Pico 2. Active high. |
| WS2812 data | GPIO22 | Via 74AHCT1G125. May be moved to any unused GPIO < 32 if routing demands; update §9 firmware defines. |
| BOOTSEL | QSPI_SS | 1 kΩ in series to a button to GND. |
| RESET | RUN | 10 kΩ pull-up to 3V3, button to GND, also on the header RESET pin. |
| SWD | SWCLK, SWDIO | 3-pin 2.54 mm header, order SWCLK / GND / SWDIO. |
| Unused | GPIO10, 11, 16–19, 23, 24, 26–39, 46, 47 | Leave unconnected. Optional: bring a few to unpopulated test pads if space allows. |

### 3.3 Power header (UNO order, left to right)

| Pin | Net | Notes |
|---|---|---|
| NC | — | |
| IOREF | 3V3 | Tells shields the logic level. |
| RESET | RUN | Active low. |
| 3V3 | 3V3 | Budget 300 mA for external loads. |
| 5V | VBUS_F | USB 5 V after the fuse. Output only. |
| GND | GND | |
| GND | GND | |
| VIN | — | Not connected (no external supply by design). |

AREF pin: not connected (RP2350 uses ADC_AVDD as its reference).

---

## 4. Schematic, block by block

Suggested sheets: `power`, `mcu`, `usb`, `headers_indicators`, `rgb`.

### 4.1 USB-C (sheet `usb`)
- 16-pin USB 2.0 Type-C receptacle.
- CC1 and CC2: 5.1 kΩ each to GND (separate resistors).
- D+ (A6+B6 tied) and D− (A7+B7 tied) → USBLC6-2SC6 ESD → 27 Ω series each → USB_DP / USB_DM. Put the 27 Ω resistors next to the MCU.
- VBUS → polyfuse (≈750 mA hold) → `VBUS_F`. 10 µF on `VBUS_F`.
- Shield → GND.
- SBU1/SBU2 unconnected.

### 4.2 Power (sheet `power`)
- U_LDO: SOT-223 3.3 V LDO, input `VBUS_F`, output `3V3`. 10 µF in, 22 µF out (0805 ceramic).
- Blue power LED: `VBUS_F` → 2.2 kΩ → LED → GND (≈1 mA). Place beside the USB-C connector.
- Core 1.1 V (`DVDD`) from the on-chip regulator, per Raspberry Pi's design:
  - VREG_VIN ← 3V3, 4.7 µF to VREG_PGND.
  - VREG_LX → L1 (3.3 µH, polarised, orientation matters) → `DVDD`, 4.7 µF to VREG_PGND.
  - VREG_FB ← `DVDD`.
  - VREG_AVDD ← 3V3 through 33 Ω, 4.7 µF to GND.
  - 4.7 µF parts: 0402, 6.3 V, X5R as in the reference.
- Decoupling: 100 nF at every IOVDD, DVDD, USB_OTP_VDD, QSPI_IOVDD and ADC_AVDD pin; one 10 µF bulk on 3V3 near the MCU. Take the exact count from the RP2350B Minimal schematic.
- ADC_AVDD: 3V3 through 10 Ω, then 1 µF + 100 nF (reduces ADC noise; optional but cheap).

### 4.3 MCU (sheet `mcu`)
- RP2354B. Internal flash, so no external flash part. QSPI_SD0–3 and QSPI_SCLK are left unconnected with no stubs; QSPI_SS goes only to the BOOTSEL circuit.
- Crystal: 12 MHz ABM8-272-T3, 15 pF + 15 pF load caps, 1 kΩ in series with XOUT.
- RUN: 10 kΩ to 3V3, tactile switch to GND.
- BOOTSEL: QSPI_SS → 1 kΩ → tactile switch → GND.
- SWD header.
- USER LED: GPIO25 → 1 kΩ → LED → GND (direct drive, ≈1.3 mA).
- I2C pull-ups: 4.7 kΩ from GPIO20 and GPIO21 to 3V3.
- Exposed pad to GND.

### 4.4 Headers and indicators (sheet `headers_indicators`)
One identical cell per pin, 20 cells (14 digital, 6 analog):

```
 3V3 ── R_led 1k ── LED(A→K) ── Drain
                                 N-MOS
 IO pin ──────────────────────── Gate
              R_pd 1M ── Gate to GND
                                 Source ── GND
```

- LED lights when the pin is high. The MCU pin sees only the gate (a few tens of pF) and 1 MΩ.
- Digital cells: XL-TD1608SYGC. Analog cells: XL-TD1608UYC.
- LED current ≈ (3.3 − 2.0) / 1 kΩ ≈ 1.3 mA; all 20 on ≈ 26 mA.
- Analog indicators are threshold indicators, not level meters: the LED turns on as the pin passes the MOSFET threshold (roughly 1.5–2.5 V). The 1 MΩ and gate capacitance load high-impedance analog sources slightly; see open item O2.
- SDA/SCL dedicated pins have no indicators.

### 4.5 RGB (sheet `rgb`)
- GPIO22 → 74AHCT1G125 (VCC = `VBUS_F`, OE tied low, 100 nF) → 33 Ω → DIN of LED1 → chain to LED4. DOUT of LED4 to a test pad.
- One shared 10 µF smoothing capacitor on `VBUS_F` at the start of the chain; no per-LED capacitors (owner decision). LED VDD = `VBUS_F`.
- Worst case 4 × 3 × 12 mA ≈ 145 mA.

### 4.6 Power budget

| Rail | Load | Max |
|---|---|---|
| 3V3 | MCU | ~100 mA |
| 3V3 | 20 indicators + USER LED | ~28 mA |
| 3V3 | External (header) | 300 mA budget |
| 5V | WS2812 ×4 | ~145 mA |
| 5V | Everything on 3V3 (LDO pass-through) | ~430 mA |
| 5V | Header 5V pin | whatever the USB source has left |

A plain USB 2.0 port only guarantees 500 mA; the 300 mA external budget assumes a 900 mA+ source.

---

## 5. Bill of materials

| Ref group | Qty | Part | Package | LCSC | Status |
|---|---|---|---|---|---|
| MCU | 1 | Raspberry Pi RP2354B | QFN-80 10×10 | C39843328 | [V] |
| Inductor | 1 | Abracon AOTA-B201610S3R3-101-T, 3.3 µH | 0806 | C42411119 | [V] |
| Crystal | 1 | Abracon ABM8-272-T3, 12 MHz, 10 pF | 3225-4P | C20625731 | [V] |
| LDO | 1 | TI TLV1117LV33DCYR (owner decision; VIN max 5.5 V) | SOT-223 | C15578 | [V] |
| USB-C | 1 | Korean Hroparts TYPE-C-31-M-12 | SMD 16P | C165948 | [V] |
| USB ESD | 1 | USBLC6-2SC6 | SOT-23-6 | C7519 | [C] |
| Polyfuse | 1 | 750 mA hold, ≥6 V | 1206 | — | [C] |
| Level buffer | 1 | TI SN74AHCT1G125DBVR | SOT-23-5 | C7484 | [V] |
| Indicator FET | 10 | Dual N-MOS, 2N7002DW-type (alt: 20 × 2N7002 SOT-23, C8545, JLC basic) | SOT-363 | — | [C] |
| LED digital + USER | 15 | XINGLIGHT XL-TD1608SYGC | 0603 | C965852 | [V] |
| LED analog | 6 | XINGLIGHT XL-TD1608UYC | 0603 | C965850 | [V] |
| LED power | 1 | XINGLIGHT XL-TD1608UBC | 0603 | C965853 | [V] |
| RGB | 4 | XINGLIGHT XL-2020RGBC-WS2812B | 2020 | C5349955 | [V] |
| Buttons | 2 | Tactile, SMD, e.g. TS-1187A-B-A-B | 5.1×5.1 | C318884 | [C] |
| Headers | 1 set | UNO female set: 10P + 8P + 8P + 6P, 2.54 mm | THT | — | [C] hand-solder or JLC THT |
| SWD header | 1 | 1×3 pin, 2.54 mm | THT | — | [C] |
| R 1 kΩ | 23 | LED ×21, XOUT, BOOTSEL | 0402 | JLC basic | [C] |
| R 1 MΩ | 20 | Gate pull-downs | 0402 | JLC basic | [C] |
| R 27 Ω | 2 | USB series | 0402 | JLC basic | [C] |
| R 33 Ω | 2 | VREG_AVDD filter, WS2812 data | 0402 | JLC basic | [C] |
| R 5.1 kΩ | 2 | CC1, CC2 | 0402 | JLC basic | [C] |
| R 4.7 kΩ | 2 | I2C pull-ups | 0402 | JLC basic | [C] |
| R 10 kΩ | 1 | RUN pull-up | 0402 | JLC basic | [C] |
| R 2.2 kΩ | 1 | Power LED | 0402 | JLC basic | [C] |
| R 10 Ω | 1 | ADC_AVDD filter | 0402 | JLC basic | [C] |
| C 100 nF | 14 | Decoupling (MCU pins, buffer) | 0402 | JLC basic | [C] |
| C 4.7 µF | 3 | VREG_VIN, DVDD, VREG_AVDD; X5R 6.3 V | 0402 | — | [C] |
| C 15 pF | 2 | Crystal load, C0G | 0402 | JLC basic | [C] |
| C 1 µF | 1 | ADC_AVDD | 0402 | JLC basic | [C] |
| C 10 µF | 4 | VBUS_F, LDO in, 3V3 bulk, WS2812 5 V smoothing | 0805 | JLC basic | [C] |
| C 22 µF | 1 | LDO out | 0805 | JLC basic | [C] |

Rules for [C] items: confirm stock and the C-number on LCSC/JLCPCB by MPN on the day of ordering; prefer JLC "basic" parts for passives to avoid extended-part fees. Do not substitute the inductor or the crystal.

---

## 6. Mechanical

- Outline, mounting holes and header positions: take from KiCad's Arduino UNO R3 template/footprint **[C]** and treat that as ground truth. Cross-check values (mils, origin at bottom-left corner, USB edge on the left):
  - Board envelope 2700 × 2100 mil (68.58 × 53.34 mm).
  - Mounting holes Ø125 mil at (550, 100), (600, 2000), (2600, 300), (2600, 1400).
  - Top row y = 2000: 10-pin header x = 740…1640 (SCL, SDA, AREF, GND, D13…D8); 8-pin header x = 1800…2500 (D7…D0). The 160 mil gap between the two is intentional and must be kept.
  - Bottom row y = 100: 8-pin power header x = 1100…1800; 6-pin analog header x = 2000…2500 (A0…A5).
- Thickness 1.6 mm, 1 oz copper, 2 layers.
- USB-C on the left edge at the position of the UNO's USB-B centre line **[C]** so UNO enclosures still fit. The barrel-jack area stays empty.
- No ICSP 2×3 header (shields that take SPI from ICSP will not work; this is accepted).

### Placement
- **Top:** MCU roughly centre-left (short USB run, even fan-out to both header rows); crystal, inductor, SMPS caps, and all decoupling tight to the MCU as in the reference layout; LDO between USB-C and MCU; buttons near the top-left edge clear of shields; one indicator LED beside each header pin (LED long axis perpendicular to the header row); USER LED and the four WS2812s in a row in the old barrel-jack area or along the USB edge; power LED beside USB-C.
- **Indicators:** MOSFETs with their 1 kΩ and 1 MΩ resistors are on the top beside their header pins (one SOT-363 per two adjacent pins); all parts are on the top side.
- **MCU orientation:** pin 1 (the dot) at the upper left when the board is viewed with USB on the left.
- **Bottom:** no parts. Nothing under the MCU, crystal or SMPS loop: that area is unbroken ground.
- Silkscreen: UNO pin name **and** GPIO number at every header pin; polarity dot for L1 matching the reference design.

---

## 7. PCB rules and routing

| Item | Value |
|---|---|
| Min track / clearance | 0.15 mm / 0.15 mm (0.127 mm allowed only for QFN escape) |
| Signal tracks | 0.15–0.2 mm |
| 3V3, VBUS_F | ≥ 0.5 mm |
| DVDD (1V1) and SMPS loop | as short and wide as the reference layout |
| Vias | 0.3 mm drill / 0.6 mm pad |
| USB D+/D− | routed as a pair, length-matched, over continuous bottom ground, no vias if possible, as short as placement allows |
| Ground | bottom layer is a ground pour; top pour stitched with vias; solid ground under MCU |

Net classes: `PWR_5V`, `PWR_3V3`, `PWR_1V1`, `USB`, `XTAL`, `IO`, `IND` (indicator drain/LED nets).

Routing order:
1. Hand-route and **lock**: SMPS loop (VREG_VIN, LX, inductor, DVDD, PGND), crystal, USB pair, all decoupling, 3V3 distribution to MCU.
2. Fan out the QFN on the top layer.
3. Export Specctra DSN → Freerouting → import SES for `IO` and `IND` nets only. Keep GND out of the autorouter; ground comes from the pours.
4. Add stitching vias, refill zones, run DRC. Zero errors, zero unconnected nets.
5. Review autorouted tracks crossing the bottom ground under the MCU and move them out.

Assembly note: parts on both sides means double-sided assembly at JLCPCB (standard PCBA), which costs more than single-sided. If cost matters more than top-side tidiness, the MOSFET cells can move to the top.

---

## 8. Work packages for agents

Each package lists its output and its acceptance check. Do them in order; WP1 must be reviewed by the owner before WP3 starts.

| WP | Task | Output | Acceptance |
|---|---|---|---|
| 0 | Create KiCad 10 project `Bruto-DUO` from the UNO R3 template; add RP2350 80-QFN symbol/footprint (KiCad library or Raspberry Pi's Minimal-KiCAD package); fetch the RP2350B Minimal design for reference | Project skeleton, libs resolved | Opens with no missing symbols/footprints |
| 1 | Draw the five schematic sheets per §4 with the pin map in §3 | `.kicad_sch` files, PDF | ERC clean; every row of §3 matches a net label; owner sign-off |
| 2 | Assign footprints and LCSC numbers as a symbol field; resolve every [C] in §5 | BOM CSV with LCSC column | Every line has an in-stock C-number |
| 3 | Board outline, holes, headers per §6; place parts | `.kicad_pcb` placed, 3D render | Header/hole coordinates match §6; nothing under MCU on bottom |
| 4 | Critical routing, step 1–2 of §7 | Locked tracks | Matches reference layout around MCU; DRC clean for routed nets |
| 5 | Freerouting pass, pours, stitching | Fully routed board | DRC zero errors, zero unconnected |
| 6 | Fabrication outputs: Gerbers, drill, JLC BOM and CPL (both sides), schematic PDF | `fab/` folder | JLC upload preview shows correct rotation for LEDs, QFN, inductor polarity |
| 7 | Firmware support per §9 | Board header + Arduino variant | Blink on GPIO25, WS2812 test, ADC read on A0–A5, UART/SPI/I2C loopbacks |
| 8 | Bring-up checklist run on first boards | Test report | See §10 |

---

## 9. Firmware notes

- pico-sdk board header: `PICO_RP2350A 0` (selects the 48-GPIO variant), `PICO_DEFAULT_LED_PIN 25`, `PICO_DEFAULT_WS2812_PIN 22`, flash size 2 MB, default UART0 on GPIO0/1, default I2C0 on GPIO20/21, default SPI1 on GPIO12–15.
- Arduino (arduino-pico core): custom variant with `pins_arduino.h` mapping D0–D13 and A0–A5 per §3.1. Confirm how the core lets a variant make SPI1 the default `SPI` object **[C]**.
- Builds must target the A4-compatible SDK (2.2.0 or later).

---

## 10. Bring-up checklist

1. First power-up from a current-limited 5 V supply on VBUS: check 3V3 and DVDD (1.1 V) before connecting to a computer.
2. USB enumerates as RP2350 boot device with BOOTSEL held at reset.
3. Flash blink; USER LED on GPIO25.
4. Drive each D and A pin high in turn; confirm the matching indicator and no neighbours.
5. With pins as floating inputs, note whether indicators stay dark (expected on A4).
6. WS2812 chain: all four LEDs, all three colours.
7. ADC: 0 V, 1.65 V, 3.3 V on each of A0–A5; compare with and without a 100 kΩ source resistor to quantify indicator loading.
8. LDO temperature with 300 mA drawn from the 3V3 pin.

---

## 11. Open items (defaults chosen; owner can override)

| # | Item | Default in this spec |
|---|---|---|
| O1 | USER LED colour | Same yellow-green part as the digital indicators |
| O2 | Analog indicator loading | Always connected. Option: a cut-able solder jumper in each analog gate line for precision measurements |
| O3 | I2C pull-ups on SDA/SCL | 4.7 kΩ fitted |
| O4 | Indicator FET package | Dual SOT-363 on the top |
| O5 | Spare GPIOs | Not broken out |
| O6 | 5V pin back-feed protection | None (5V pin is output only, as stated in R5) |
| O7 | D10–D13 SPI pin group | GPIO12–15 (SPI1). Alternative GPIO32–35 keeps SPI0 but puts those pins above GPIO31 |

---

## 12. References

- Raspberry Pi, "Hardware design with RP2350" and Minimal KiCad design: https://pip.raspberrypi.com/categories/1214-rp2350
- RP2350 A4 / RP2354 announcement: https://www.raspberrypi.com/news/rp2350-a4-rp2354-and-a-new-hacking-challenge/
- RP2354B on LCSC: https://www.lcsc.com/product-detail/C39843328.html
- Inductor on LCSC: https://www.lcsc.com/product-image/C42411119.html
- Crystal on LCSC: https://lcsc.com/product-detail/crystals_abracon-llc-abm8-272-t3_C20625731.html
- XL-2020RGBC-WS2812B on LCSC: https://lcsc.com/product-detail/RGB-LEDs-Built-in-IC_XINGLIGHT-XL-2020RGBC-WS2812B_C5349955.html
