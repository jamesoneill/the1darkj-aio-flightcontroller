# Flight subsection source register

Reviewed on 4 December 2026. All pin numbers derive from primary manufacturer documents or tagged firmware, not a retailer pin summary. This record distinguishes verified evidence from engineering proposals.

## Manufacturer documents

| ID | Source | Version/pages inspected | Used for |
|---|---|---|---|
| AT32-DS | https://www.arterychip.com/download/DS/DS_AT32F435_437_V2.30_EN.pdf | V2.30, 23 Mar 2026; pp36–44,71–72,119–120 | CGU7 package pin numbers; alternate functions; GPIO thresholds/drive; unusual PH2/PH3;3.17mm exposed pad |
| AT32-product | https://www.arterychip.com/en/product/AT32F435.jsp | Current manufacturer product table | QFN48 availability,1MiB CG variant, supply and family resource context |
| TDK-DS | https://product.tdk.com/system/files/dam/doc/product/sensor/mortion-inertial/imu/data_sheet/ds-000347-icm-42688-p-v1.6.pdf | DS-000347 v1.6; pp20–22,54–56 | ICM-42688-P package pins, reserved/FSYNC grounding, VDD/VDDIO bypass, SPI and package geometry |
| TDK-product | https://www.invensense.tdk.com/en-us/products/consumer/icm-42688-p | Current product page advertises datasheet v1.9 | Device status and package; latest datasheet revision review remains required because the inspectable pin/circuit PDF was v1.6 |
| SILABS-DS | https://www.silabs.com/documents/public/data-sheets/efm8bb51-datasheet.pdf | Rev 1.1; pp3,20,32,44–47 | Exact EFM8BB51F16G-C-QFN20,1.8–5.5V normal supply, I/O limits and pins |
| ABRACON-DS | https://abracon.com/Resonators/abm8.pdf | Revised 29 Jul 2020; pp1–2 | Candidate8MHz family,18 pF load and high ESR at 8 MHz; exact crystal not released |
| MURATA-100n | https://search.murata.co.jp/Ceramy/image/img/A01X/G101/ENG/GRM155R71C104KA88-01.pdf | Manufacturer part sheet |100nF16V X7R0402 candidate GRM155R71C104KA88D |

Artery V2.12 was initially downloaded for comparison, then superseded by V2.30 for the pin allocation. Its older pinout was not used to override the latest table. The cached full PDF copies are engineering references and are not needed in the deliverable archive.

## Betaflight 2026.12.1

Repository: https://github.com/betaflight/betaflight ; tag 2026.12.1; inspected commit `f788303e009a5d3b5f151345db622bd756b0b7e0`.

| Path under repository | Finding |
|---|---|
| `src/platform/AT32/timer_at32f43x.c` | PB6/TMR4CH1,PB7/TMR4CH2,PA3/TMR2CH4 and secondPB1 occurrence/TMR3CH4 |
| `src/main/pg/timerio.c` | `TIMER_PIN_MAP` argument meaning;1-based occurrence is separate from GPIO MUX |
| `src/platform/AT32/timer_def.h` | Timer MUX and DMA macro definitions |
| `src/platform/AT32/dma_reqmap_mcu.c` | DMA options0–6=DMA1CH1–7;7–13=DMA2CH1–7; DMAMUX timer/SPI/UART/ADC request map |
| `src/platform/AT32/target/AT32F435G/target.h` | VCP/SPI/UART/I2C capabilities; `USE_DSHOT_DMAR` explicitly undefined |
| `src/platform/AT32/serial_uart_at32f43x.c` | UART1PA9/10; UART2PA2/PB0(MUX6RX); UART3PB10/11; UART7PB4TX |
| `src/platform/AT32/bus_i2c_atbsp_init.c` | I2C2PH2/PH3 MUX4 and open-drain/pull-up selection |
| `src/platform/common/stm32/bus_spi_pinconfig.c` | AT32 branch: SPI1PA5/6/7, SPI2PB13/14/15 MUX5 |
| `src/main/pg/bus_spi.c`, `src/main/pg/serial_uart.c` | Per-instance DMA-option configuration macros |
| `src/main/drivers/accgyro/accgyro_spi_icm426xx.c` | ICM-42688-P detection/support,24MHz maximum SPI setup |
| `src/main/sensors/opticalflow.c`, `src/main/sensors/rangefinder.c` | Native chosen PMW3901/VL53L1X acquisition path not provided |

Upstream files retain their GPL headers in the internal `sources/` cache. None is represented as our own implementation. The resource fragment is independently written. See `upstream-source-audit.csv` for per-file Git blob and SHA256 checks against upstream tree metadata. This source inspection is not a successful firmware compilation or runtime timing test.

## ESC and radio provenance

| Repository | Inspected commit | License/evidence |
|---|---|---|
| https://github.com/bird-sanctuary/bluejay |0368d114b72f3939ea49c671b199bf0d13d9079d | `src/Layouts/BB51/A.inc`; GPL-3.0-or-later header; logical pins/polarities only |
| https://github.com/fishpepper/tinyPEPPER |bf62c6cb189f7c47af3f74e92bf46a44e15586e6 | `single_esc.sch`, README and LICENSE; CERN OHL 1.2; no copied circuit in deliverable |
| https://github.com/ExpressLRS/ExpressLRS-Hardware |98b4ce0eea727e9da4fd2483aed0ebae0b6561d8 | RX_Nano v1.0–1.2; root circuit reuse license not established |
| https://github.com/AnyLeaf/elrs-hardware |7302cdf9603394e0e5582ab852437479b31553e1 | Native single-radio schematic and2023-02-11BOM; MIT, Copyright 2023 AnyLeaf LLC; no copied circuit in deliverable |

The reference comparison and its limitations are in `esc-elrs-feasibility.md`. Existing commercial1S BB51 support is corroborated by https://betafpv.com/products/matrix-1s-brushless-flight-controller ; this does not supply a licensed reference circuit or validate our current rating.

## Deliverable license boundaries

The custom MCU/IMU symbols and pin allocation were authored from factual datasheet pin information. Generic passive/test symbols and footprint snapshots come from the installed KiCad 10 libraries. See their accompanying notice and license URL. Full downloaded third-party circuits/code are confined to `sources/`; they are not embedded in the supplied FC/IMU schematic. Do not imply that the source audits qualify a finished aircraft or confer certification.
