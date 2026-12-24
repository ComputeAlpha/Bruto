# Bruto-DUO-DLX — Addendum to the Bruto-DUO Specification (rev 0.1)

Read together with `Bruto-DUO-Spec.md` (the "base spec"). Everything in the base spec applies unless this addendum changes it. Section numbers prefixed "base §" refer to that file.

Status legend: **[V]** verified against a source while writing this, **[C]** to be confirmed by whoever executes the step.

---

## A1. What the DLX is

| | Bruto-DUO | Bruto-DUO-DLX |
|---|---|---|
| MCU | RP2354B (2 MB flash in package) | RP2350B (no internal flash) |
| Flash | internal 2 MB | external 16 MB, Winbond W25Q128JVPIQ, WSON-8 6×5 mm |
| PSRAM | none | 8 MB, AP Memory APS6404L-3SQR-ZR, USON-8 3×2 mm |
| Everything else | — | identical: headers, pin map, indicators, USB-C, power, RGB, buttons, SWD |

RP2350B and RP2354B share the same QFN-80 package and pinout, so the MCU footprint and all GPIO assignments in base §3 are unchanged.

---

## A2. Design decisions

1. **Separate PCB and SKU (owner decision, 2026-12-24).** The DLX is its own board (`boards/bruto-duodlx`), because the memories make it 2–3× as expensive. It started as a copy of the DUO and shares everything outside the MCU area. The DUO board carries no memory footprints and base §4.3 (QSPI pins left unconnected) still applies to it.
2. **PSRAM chip select on GPIO47.** The RP2350 allows the second QSPI chip select (XIP_CS1n) only on GPIO0, 8, 19 or 47. GPIO0 and GPIO8 are D1 and D8 on this board. GPIO47 was unused in the base spec and is the pin the Pimoroni Pico Plus 2 uses for the same APS6404 part, so existing PSRAM support code works with a one-line pin setting.
3. **Flash and PSRAM share the QSPI data and clock lines**; only the chip selects differ. Flash is on QSPI_SS (CS0, boot device); PSRAM is on GPIO47 (CS1).
4. **Flash variant is the "IQ" part on purpose.** It ships with quad mode enabled, which is what the RP2350 boot path expects. Do not substitute the "IM" variant without checking.

Consequence for the pin map: **GPIO47 (ADC7) is no longer spare.** Remove it from the "Unused" row of base §3.2. No header pin is affected.

---

## A3. Schematic changes

Add a sheet `memory` (or extend `mcu`).

### A3.1 Flash, U_FLASH (W25Q128JVPIQ)

| Flash pin | Net |
|---|---|
| /CS | QSPI_SS |
| CLK | QSPI_SCLK |
| DI (IO0) | QSPI_SD0 |
| DO (IO1) | QSPI_SD1 |
| /WP (IO2) | QSPI_SD2 |
| /HOLD (IO3) | QSPI_SD3 |
| VCC | 3V3, 100 nF at the pin |
| GND, exposed pad | GND |

- BOOTSEL circuit stays as in the base spec: QSPI_SS → 1 kΩ → button → GND.
- Add a 10 kΩ pull-up footprint from QSPI_SS to 3V3, **not fitted** by default (the reference design treats it the same way for this flash family).

### A3.2 PSRAM, U_PSRAM (APS6404L-3SQR-ZR)

| PSRAM pin | Net |
|---|---|
| CE# | GPIO47 (`PSRAM_CS`) |
| CLK | QSPI_SCLK |
| SI/SIO0 | QSPI_SD0 |
| SO/SIO1 | QSPI_SD1 |
| SIO2 | QSPI_SD2 |
| SIO3 | QSPI_SD3 |
| VDD | 3V3, 100 nF at the pin |
| VSS, exposed pad | GND |

- **10 kΩ pull-up from `PSRAM_CS` to 3V3, fitted.** GPIO47 is high-impedance during reset and boot; without the pull-up the PSRAM could respond to flash traffic on the shared bus and stop the board booting.
- Take pin numbers from the datasheets when drawing the symbols **[C]**.

### A3.3 Part differences between the two boards

| Part | DUO board | DLX board |
|---|---|---|
| U_MCU | RP2354B | RP2350B |
| U_FLASH + its 100 nF | absent | fitted |
| U_PSRAM + its 100 nF | absent | fitted |
| 10 kΩ `PSRAM_CS` pull-up | absent | fitted |
| 10 kΩ QSPI_SS pull-up | absent | footprint only, not fitted |

Each board has its own schematic, PCB and BOM.

### A3.4 Power budget change

Flash and PSRAM together add roughly 40 mA peak on 3V3. The 300 mA external 3V3 budget in base §4.6 still holds with the SOT-223 regulator.

---

## A4. BOM delta (DLX relative to DUO)

| Change | Qty | Part | Package | LCSC | Status |
|---|---|---|---|---|---|
| Remove | 1 | RP2354B | QFN-80 | C39843328 | — |
| Add | 1 | Raspberry Pi RP2350B (A4 stepping preferred) | QFN-80 10×10 | C42415655 | [V] number; stock was patchy, check on order day |
| Add | 1 | Winbond W25Q128JVPIQ | WSON-8 6×5 | C190862 | [V] |
| Add | 1 | AP Memory APS6404L-3SQR-ZR | USON-8 3×2 | C3040877 | [V] number; JLCPCB showed it unavailable at one point, check |
| Add | 2 | 100 nF | 0402 | JLC basic | [C] |
| Add | 1 (+1 unfitted) | 10 kΩ | 0402 | JLC basic | [C] |

Fallback if the USON PSRAM is out of stock: the SOP-8 version (APS6404L-3SQR-SN, C5333729) is electrically the same but needs a different, larger footprint. Decide before layout, not after.

---

## A5. Layout additions

- Place U_FLASH and U_PSRAM on the **top** side, next to the MCU edge that carries the QSPI pins. As laid out, the small PSRAM sits nearest the MCU and the flash next to it; every line runs MCU → PSRAM → flash without a stub. This is the same edge region as USB and the core regulator, so place the regulator loop first (it has priority), then the memories, then the USB series resistors.
- Route QSPI_SCLK and SD0–SD3 through both memories as one continuous run, with no branches longer than a couple of millimetres. Target total length under about 20 mm and keep the five lines within a few millimetres of each other in length.
- No vias on QSPI_SCLK if avoidable. Unbroken ground on the bottom layer under the whole run.
- `PSRAM_CS` comes from GPIO47, which sits on the analog-pin side of the package. It is a slow signal; it may cross the board on the bottom layer, but keep it out from under the crystal and regulator loop.
- Decoupling capacitor for each memory within 2 mm of its VCC pin.
- WSON and USON packages have pads under the body: use the manufacturer land pattern, and include the exposed-pad paste openings. These parts are for machine assembly; note this for anyone planning to hand-solder.
- These nets are hand-routed and locked in base §7 step 1, before the autorouter runs. Add net class `QSPI` (0.15–0.2 mm tracks).

---

## A6. Firmware notes (DLX)

- Flash size 16 MB in the board header and in the Arduino variant.
- `PICO_RP2350A 0` as in the base spec.
- PSRAM is not available at reset. Start-up code must: set GPIO47 to the XIP_CS1 function, put the PSRAM into quad mode, program the QMI chip-select-1 timing, and enable writes to that window. The PSRAM then appears at address 0x11000000.
- arduino-pico: define the PSRAM chip-select pin as 47 in the variant; the core then offers PSRAM heap functions **[C]** exact macro name.
- Clocking: at a 150 MHz system clock use a QSPI divider of 2 (75 MHz). This PSRAM grade is rated 84 MHz for general access, so do not run the bus at the undivided system clock.
- Flash writes temporarily disturb the QSPI interface settings. Code that writes to flash at runtime (file systems, settings storage) must restore the PSRAM timing afterwards, and must not touch PSRAM data during the write.
- PSRAM is much slower than internal RAM. Put large buffers, lookup tables and heaps there; keep stacks, interrupt handlers and tight inner-loop data in internal RAM. Multi-core atomic operations are only guaranteed in internal RAM.

---

## A7. Work-package changes

| WP | Addition for DLX |
|---|---|
| 1 | Add `memory` sheet per A3 in the DLX project. ERC clean. |
| 2 | Produce the DLX BOM from the DLX schematic. |
| 3–4 | Place and hand-route memories per A5 before USB series resistors are finalised. |
| 6 | A full fabrication set (Gerbers, BOM, CPL) for each board. |
| 7 | DLX board header and Arduino variant; PSRAM init. |
| 8 | Extra bring-up steps below. |

### Extra bring-up steps (DLX)

1. With BOOTSEL held, board enumerates as an RP2350 boot device and reports 16 MB after a flash-size probe.
2. Program and verify a full 16 MB image (address-pattern test).
3. PSRAM: read ID, then full 8 MB write/read-back with a pseudo-random pattern, at 75 MHz, repeated after warming the board.
4. Write to flash while PSRAM holds data; confirm the PSRAM contents and access still work afterwards.

---

## A8. Open items (defaults chosen; owner can override)

| # | Item | Default |
|---|---|---|
| D1 | One shared PCB vs. a separate DLX PCB | **Decided: separate DLX PCB/SKU** |
| D2 | PSRAM chip-select pin | GPIO47 (alternative: GPIO19, also unused) |
| D3 | PSRAM package if USON is unavailable | Stay with USON-8; SOP-8 only by explicit decision before layout |
| D4 | Bring out a "PSRAM fitted" silkscreen tick-box / variant marking | Not needed: separate boards, each with its own name on the silkscreen |

---

## A9. References

- W25Q128JVPIQ on LCSC: https://www.lcsc.com/product-detail/C190862.html
- APS6404L-3SQR-ZR on LCSC: https://www.lcsc.com/product-detail/C3040877.html
- APS6404L-3SQR datasheet (package and speed grades): https://www.pjrc.com/store/APS6404L_3SQR.pdf
- RP2350B on LCSC: https://www.lcsc.com/product-detail/C42415655.html
- Pimoroni Pico Plus 2 (same flash/PSRAM arrangement, CS on GPIO47): https://nuttx.apache.org/docs/latest/platforms/arm/rp23xx/boards/pimoroni-pico-2-plus/index.html
- Raspberry Pi, "Hardware design with RP2350": https://pip.raspberrypi.com/categories/1214-rp2350