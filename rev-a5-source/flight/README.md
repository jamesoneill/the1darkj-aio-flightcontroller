# Flight electronics — Rev A4 engineering subsection

**Date: 4 December 2026. Status: connected FC/IMU subsection and checked resource proposal. The main AIO is not production ready.**

This work keeps the requested AT32F435CGU7, selects the supported ICM-42688-P IMU, and assigns physical QFN48 pins for four motors, UART ELRS, GPS, N6, analogue OSD, downward optical flow and range, an optional forward range head, USB and SWD. There is no need to enlarge the flight MCU package for these interfaces. The allocation consumes essentially all 39 GPIO, including clock and debug pins; future additions require a deliberate tradeoff.

## What is actually included

`subsection/whoop-fc-imu-rev-a4.kicad_sch` is a native, connected KiCad schematic with the MCU, IMU, bypass capacitors, reset/boot conditioning, a candidate crystal network and six debug test pads. A project file, local symbols, local footprint dependencies, proposed AT32 QFN footprint, PDF, XML netlist and actual ERC report accompany it. It is an electrical subsection intended to merge with the other AIO sheets. It is **not a PCB layout, completed main-board schematic or fabrication package**.

`pin-resource-allocation.csv` covers all 49 physical pads, including the exposed ground pad. `betaflight-resources.h` is an unbuilt resource fragment; it is not a ready-to-flash firmware target. `fc-subsection-bom.csv` contains per-board and four-board quantities and marks unresolved MPNs explicitly. There are no substitutions disguised as selected parts.

The native schematic was generated and exported with KiCad 10.0.8. Its netlist was checked against 111 declared physical component-pin connections: **zero mismatches**. ERC found **zero errors and 29 warnings**. Twenty-eight warnings are the named interfaces to circuits outside this subsection; the remaining warning is the configurable IMU INT2/FSYNC/CLKIN pin tied to ground as in TDK's reference application. No ERC warnings are suppressed. This result demonstrates the limited subsection's connectivity, not whole-AIO electrical completeness.

## MCU and IMU choices

Artery's official AT32F435/437 V2.30 datasheet identifies CGU7 as the QFN48 / 1 MiB flash part. Figure7 and the package pin table, not a larger LQFP target, define our actual pins. The package body is nominal 6 × 6 × 0.85 mm; the exposed pad is **3.17 × 3.17 mm nominal**, with 0.4 mm lead pitch. A common 6 mm QFN48 footprint with a 4.2 mm exposed pad is unsuitable. The supplied custom land-pattern proposal still requires independent manufacturer-library, stencil and assembly review. See [Artery datasheet, pp36–44 and119–120](https://www.arterychip.com/download/DS/DS_AT32F435_437_V2.30_EN.pdf).

The exact IMU candidate is **TDK ICM-42688-P**, using dedicated SPI1 and its INT1 data-ready pin. The tagged Betaflight driver identifies ICM_42688P_SPI, and TDK's application circuit specifies the connected reserved pins, grounded unused FSYNC input and local VDD / VDDIO bypassing. The supplied generic KiCad LGA14 body/pin arrangement is a proposed land pattern whose solder dimensions need review against TDK assembly guidance. Its physical rotation is not yet chosen. A printed FRONT arrow cannot determine the final firmware gyro alignment until placement is fixed and verified on hardware. See [TDK datasheet, pp20–22 and54–56](https://product.tdk.com/system/files/dam/doc/product/sensor/mortion-inertial/imu/data_sheet/ds-000347-icm-42688-p-v1.6.pdf) and [tagged driver](https://github.com/betaflight/betaflight/blob/2026.12.1/src/main/drivers/accgyro/accgyro_spi_icm426xx.c).

## Interface allocation

| Function | MCU pins | Contract |
|---|---|---|
| Gyro SPI1 | PA5 SCK, PA6 MISO, PA7 MOSI, PA4 CS, PA15 INT | Dedicated gyro bus |
| Shared SPI2 | PB13 SCK, PB14 MISO, PB15 MOSI | OSD / flow / optional flash have separate CS |
| OSD | PB12 CS | MAX7456-compatible firmware interface; complete video circuit is another sheet |
| PMW3901 | PA8 CS, PB9 reset, PB3 motion | Driver required; maximum 2 MHz transactions |
| I2C2 range bus | PH2 SCL, PH3 SDA | External 2.8 V pull-ups; no internal 3.3 V pull-ups |
| Downward/front range reset | PC14 / PC15 | Open-drain XSHUT; optional front head unpopulated baseline |
| UART ELRS / CRSF | USART1 PA9 TX, PA10 RX | Independent receiver MCU; not an SPI receiver |
| GPS | USART2 PA2 TX, PB0 RX | PB0 MUX6 verified in tagged driver; no PPS pin reserved |
| N6 | USART3 PB10 TX, PB11 RX | Correct normal directions; do not copy a swapped third-party config |
| Optional VTX control | UART7 PB4 TX | Half-duplex single wire; protocol configuration pending |
| Optional FC blackbox | PB5 CS on SPI2 | DNP pending shared-bus budget |
| AI / video power enable | PB2 / PB8 | External 100 kΩ pull-downs; hardware power-path circuits are not on this sheet |
| Voltage / current | PA0 / PA1 | Scaled and filtered 0..VDDA signals from power sheet |
| USB | PA11 D−, PA12 D+ | Connector, ESD, host power isolation/detection remain external |
| SWD | PA13, PA14, NRST | Six pads include 3.3 V reference, GND and BOOT0 |
| Status LED | PC13 | Sink current; never use as a sourcing LED output |

The primary sensor subsection owns the PMW and ToF ICs and sensor rail generation. This FC sheet owns the MCU endpoints, so the sensor circuits are not duplicated. Supplies are `+3V3_FC` and `+3V3_IMU`; the MCU analogue supply derives through R101, a0Ω link, with local decoupling. R101 does not promise a low-noise regulated rail. The MCU's **VBAT pin goes to3.3V**, not the cell.

### I2C and XSHUT electrical levels

Artery Table36 p71 gives minimum recognized high level of `0.31 × VDD + 0.8V`:1.823V at 3.3 V and1.916V at 3.6 V. Therefore 2.8 V pull-ups can drive PH2/PH3 directly while both rails are valid. XSHUT uses PC14/PC15 in open-drain mode with 2.8 V pull-ups. All internal 3.3 V pull-ups must remain disabled. PC13/14/15 have a 3 mA backup-domain output limitation. Address assignment must first reset the participating sensors and then bring them up individually when the optional front head is fitted. Power-on/off backfeed and bus rise-time with the optional harness still require verification.

## Timer and DMA proposal

Betaflight 2026.12.1 `AT32F435G/target.h` explicitly undefines `USE_DSHOT_DMAR`. This proposal uses separate timer-channel DMA. It does not assume burst mode from another manufacturer's configuration.

| Motor | Default QUADX location | Pin / package pad | Timer / MUX | Timer occurrence | DMA option / channel |
|---|---|---|---|---:|---|
| M1 | Rear right | PB6 /42 | TMR4 CH1 /2 | 1 | 0 / DMA1 CH1 |
| M2 | Front right | PB7 /43 | TMR4 CH2 /2 | 1 | 1 / DMA1 CH2 |
| M3 | Rear left | PA3 /13 | TMR2 CH4 /1 | 1 | 2 / DMA1 CH3 |
| M4 | Front left | PB1 /19 | TMR3 CH4 /2 | 2 | 3 / DMA1 CH4 |

The occurrence value is the 1-based instance of that pin in Betaflight's `fullTimerHardware[]`, not the MUX value. The DMA choices are supported by the tagged AT32 DMAMUX mapping. SPI1 RX/TX takes options 4/5; SPI2 RX/TX 6/7; USART1 RX/TX 8/9; ADC1 option11. Options 10/12/13 remain unallocated. GPS and N6 use interrupt-driven serial in this proposal, so their throughput and CPU load must be bounded. This is a collision-free allocation on paper and in the supplied resource fragment; there has been no firmware build or runtime DMA capture.

## Software gates that remain

Stock2026.12.1 contains no raw PMW3901 SPI detection path or VL53L1X acquisition path for this wiring. Define a custom implementation with timestamped flow, range validity, gyro rotation compensation, sensor/frame alignment and a bounded estimator update. The `WHOOP_CUSTOM_...` names in the fragment deliberately do not impersonate existing Betaflight configuration options.

Keep SPI1 available for gyro deadlines. The SPI2 arbiter must select the PMW's correct speed/mode, release inactive CS pins and bound OSD/optional-flash transactions. A slow sensor transaction cannot monopolize a flight task. The N6 link needs a specified packet schema, bounded frequency, age/expiry checks and tested behavior when N6 is off or rebooting. Board registration, firmware feature sizing, resource defaults, power-enable startup modes, gyro alignment and battery/current calibration remain unfinished.

## Clock and BOM gates

Eight MHz is consistent with existing AT32 Betaflight board configurations, but the exact crystal is intentionally unselected. The initial 27 pF load capacitors imply 13.5 pF series load plus board/pin stray capacitance. The reviewed Abracon ABM8 family includes 8 MHz and 18 pF load, but lists up to 400 Ω ESR for 8–9.999 MHz; start-up gain margin must be checked with the Artery oscillator specifications. Do not order a generic 8 MHz part simply because the schematic says 8 MHz. Several bypass MPNs also remain unselected pending dielectric/DC-bias checks. Known part candidates are named in the BOM; this is not a released purchasing list.

## Main-board release status

The separate `esc-elrs-feasibility.md` records the1S ESC and receiver reference findings. Neither circuit is incorporated as a validated main-board block here. Before releasing even the first four prototypes, finish the missing circuits and references, merge and independently inspect the netlist, settle clock/passive/footprint MPNs, place/route the whole board, run whole-board ERC/DRC/parity, review RF/thermal/optical/mechanical fits and produce assembly/test data. Hardware validation then establishes motor current, minimum loaded cell voltage, video quality, RF performance and estimator behavior. No 5 A/channel rating or flight endurance is established by this package.

## Reproduction and provenance

Run `python3 generate_fc.py`, then KiCad CLI ERC/netlist/PDF exports. `verify_fc.py` regenerates the connectivity report from the exported XML and the declared component map. Sources and commit identities are in `source-register.md`. Cached full third-party PDFs/code remain under `sources/` for engineering audit and can be omitted from the deliverable archive. Generic KiCad library snapshots retain their normal CC-BY-SA4.0 library license with the KiCad library exception; see `subsection/vendor/NOTICE.md`.
