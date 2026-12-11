# WHOOP AIO — Rev A4 / P1 engineering review

**4 December 2026 · target batch: four main AIO boards · production release: NOT READY**

**Artwork update, 5 December 2026:** added exact lowercase **the1darkj** branding to the top silkscreen, centred below the revision marking. The native board, plots, renders and review-sheet heading have been updated. The A4 electrical baseline and release status are unchanged.

This revision implements the requested forward arrow and visual identity in native KiCad, and advances the lean AIO from an architecture drawing to several connected circuit subsections. It does not contain a finished, routed main flight-controller PCB. The main board must not be ordered from the mechanical template.

The requested direction is preserved: a custom tiny-whoop AIO for efficient 1S Li-ion flight, Betaflight, integrated UART ELRS, GPS, analogue camera/video power, a reservoir capacitor, onboard AI/model memory, and a shared tap of the existing camera. The initial four-board sensor population remains one downward flow sensor and one downward ToF per board. Front range is optional; rear, side and upward heads remain removed.

## 1. Appearance and physical front

The board presentation uses black solder mask, white silkscreen and gold-coloured exposed pads. A bold 4 × 5 mm silkscreen arrow identifies the camera/front edge. There is a matching readable arrow underneath, pointing toward the same physical edge. Camera pads and optional front-ToF pads sit along that edge. No decorative LEDs or decorative copper are added.

Motor labels use the default Betaflight QUADX positions: M4 front-left, M2 front-right, M3 rear-left and M1 rear-right. BAT+ and BAT− are clearly marked at the rear. The board also has a 1S label, revision mark and serial space. Proposed four-unit identifiers are P1-001 through P1-004. This numbering does not mean those boards have been built.

The native preview intentionally shows the bare orientation template. Central branding and the serial field can move to accommodate component placement. The forward indication and polarity must remain visible on the populated board. The firmware's gyro/flow alignment and motor mapping must be verified against the physical arrow; the artwork does not configure them automatically.

## 2. Frame dimensions are targets

| Item | A4 planning target |
|---|---|
| Board outline | 33 × 33 mm, 2 mm corner radii |
| Mounting grid | 25.5 × 25.5 mm |
| Mount holes | Four Ø3 mm NPTH, pending selected grommets |
| PCB thickness / layers | 1 mm / six copper layers, illustrative rather than a released stackup |
| Front edge | Camera and optional forward-ToF wiring |
| Rear edge | Battery input |
| Bottom side | Downward PMW3901 lens and VL53L1X windows |
| Frame model supplied | Board-body STEP target only, not a finished frame |

Full electronic fit in this envelope is unproved. Power copper, N6 escape routing/decoupling, radio clearances, sensor apertures, solder access and mechanical hardware all consume area beyond component bodies. The outline may need adjustment after real placement. Do not finalize a custom frame solely around this drawing.

The flow part uses the newer L214-ZSZ optical assembly. The manufacturer specifies a 6 × 6 × 3.08 mm combined package; the older 2.28 mm figure belongs to different optics. Bottom clearance must additionally cover solder, tolerances, vibration and impact. Keep the battery and strap away from the optical views. The marked 12 × 12 mm and 8 × 6 mm reservations are planning allowances, not proven optical cones [1].

## 3. Native electronics now included

| Directory | Actual deliverable | Status |
|---|---|---|
| `mechanical/` | Native board template, top/bottom arrow, plots, renders, dimension sheet, STEP and numeric geometry | Mechanical only; no electrical nets or routed tracks |
| `flight/` | Connected AT32F435CGU7 and ICM-42688-P schematic, local libraries, 49-pad resource CSV, candidate BOM and unbuilt Betaflight resource fragment | FC/IMU subsection; clock/passives/firmware and other interfaces unfinished |
| `sensors/` | Connected PMW3901 plus downward VL53L1X, sensor LDOs, shared 2.8 V bus and optional front pads | Connected subsection; optics, bias/assembly details and drivers need closure |
| `vision/` | Connected analogue tap/decoder sheet; auxiliary buck/prototype flash sheet; N6 signal and power-ball tables | N6 full circuit, sequencing and power-off interfaces unfinished |
| `power-entry/` | Connected battery reservoir/ceramics and numeric capacitor footprint | Passive input subsection; main converters/protection/distribution unfinished |
| Root CSVs | Release status and four-unit bring-up record template | Planning records, not measured results |

These sheets are standalone working sections. They have not been merged into a unified AIO schematic or transferred to a routed board. There are no main-board fabrication Gerbers, drill package or pick-and-place file in this release. A file named as a BOM is a **subsection** BOM with explicit unresolved entries, not a complete purchasing list.

## 4. Engineering decisions and corrections

### Flight resources

The actual AT32 QFN48 allocation fits four motor outputs, dedicated gyro SPI, shared peripheral SPI, three full UARTs for ELRS/GPS/AI, range I2C, two XSHUTs, USB and debug. It uses essentially all available GPIO. ICM-42688-P is the selected supported IMU candidate.

The custom AT32 footprint uses a 3.17 mm exposed-pad proposal drawn from Artery's package data. A common 4.2 mm exposed-pad footprint is not a suitable substitute. Tagged Betaflight 2026.12.1 disables DShot DMA burst for this target; the resource proposal instead assigns individual timer-channel DMA. It is not a compiled firmware build [2,3].

The flow and range devices connect directly to the flight MCU. Their supplies are independent of AI enable. The ToF bus uses external 2.8 V pull-ups and open-drain MCU pins, with internal 3.3 V pull-ups disabled. The always-powered design still needs startup/shutdown/backfeed checks. The optional front-head pad order is 2.8 V, GND, SCL, SDA, reserved GPIO1 and XSHUT; GPIO1 is unused at the lean host.

### Shared camera and AI

The native video circuit has one camera termination, two buffered outputs, a pilot OSD branch and a separately isolated AI branch. The AI branch uses TVP5150AM1 conversion; no second scene camera and no onboard receiver of our own RF VTX signal are added. The video buffer is powered with the video system, independently of AI inference.

The 8 × 8 mm STM32N657Z0H3Q package can support the proposed camera pin assignment with **quad** flash. Octal flash consumes the only bonded camera D5 pin. BootROM supports a compatible serial-NOR boot path, so a four-bit runtime memory bus is a workable design direction. Optional PSRAM has no committed footprint in this revision. 32 MiB nonvolatile storage remains the goal [4,5].

Camera pixel clock shares PA6 with BOOT1. The capture sheet therefore includes a default-disabled clock buffer and a boot-strap pulldown. Reset behavior, field capture and timing still require hardware and firmware validation. The N6 signal/power tables are detailed pin reviews; they do not substitute for a complete MCU schematic.

The previously identified W25Q256JVEIQ memory is now marked not recommended for new designs by its manufacturer. It remains labelled prototype-only in the working sheet. A production replacement needs a grade-specific datasheet, boot-command/default-state check and sourcing review. No unverified replacement has been silently approved. See the vision source register for the current primary listings.

The complete N6 power system must implement its main/always-on/auxiliary sequencing and discharge requirements. A single AI enable switch feeding every rail is insufficient. The FC-to-AI serial link and debug also need isolation that remains correct when AI is off. These are concrete open electrical tasks, not simply firmware preferences [6].

### Battery reservoir

The capacitor is now explicitly **across BAT+ and BAT− in parallel**. The starting candidate is Panasonic 6SVPC220MV,220 µF/6.3 V. This replaces the older 6SVPC220M, marked not recommended for new designs in the current catalogue. The C6 pad geometry was independently checked and corrected to the manufacturer's 2.1 mm gap,9.1 mm outer span and1.6 mm pad width [7,8].

Its final value/rating require actual insertion and motor-switching waveforms. The reservoir does not compensate for an unsuitable cell, insufficient power conversion or excessive board impedance. Low-voltage operation and flight endurance cannot be established without the actual cell, motors, props, camera and VTX.

### ESC and radio

EFM8BB51 is a viable 1S ESC controller candidate, with a documented supply range different from older tinyPEPPER MCUs. A battery-referenced complementary P/N MOSFET bridge is a defensible next topology. Exact FETs, gates, BEMF sensing, DShot voltage margins, transients, copper and thermal limits are not designed to completion. 5 A/channel remains an unvalidated target [9].

Integrated UART ELRS remains required. An inspectable MIT-licensed AnyLeaf reference was reviewed, but its SX1280 README versus SX1281 schematic/BOM discrepancy and front-end/diversity changes require resolution before reuse. No upstream radio or ESC board was copied into a claimed complete AIO. GPS and antenna/RF integration, analogue OSD and the remaining power/USB circuits also remain unfinished.

## 5. Verification actually performed

| Scope | Recorded evidence | Practical limit |
|---|---|---|
| Mechanical | Native KiCad parse, plots and renders; both arrow tips at the same physical front edge; pad geometry read back | No electrical implementation or component-fit proof |
| FC/IMU | 111 component-pin/net checks with zero mismatches; ERC 0 errors and 29 unsuppressed warnings | 28 external-boundary warnings and 1 configurable IMU pin warning; no full-board validation |
| Lean sensors | 101 symbol-pin/net checks with zero mismatches; ERC 0 violations | Sensor circuit only; no placement, drivers or bench data |
| Power entry | 8 symbol-pin/net checks with zero mismatches; ERC 0 violations; independent polarity check | Passive reservoir only |
| Vision | 126 checks passed on exported pins/nets, camera order, topology and N6 ball tables | Capture retains 7 power-input errors/10 boundary warnings; power-memory retains 4 errors/4 warnings at unfinished interfaces |
| Custom footprints | Independent review corrected PMW mask apertures and capacitor lands; corrected generated files read back | Manufacturing process, paste and final orientation still need review |

KiCad version for these results is 10.0.8. The main mechanical template has 14 footprints, zero tracks and zero named electrical nets. Zero tracks is recorded as its actual scope, not a successful routing result. No main board has been fabricated, powered, RF-tested or flown.

## 6. Work required before the four-board fabrication release

1. Complete ESC channels and logic interfaces, integrated ELRS and GPS/RF, OSD/VTX interface, USB and the full power system.
2. Complete the N6 circuit, sequencer and powered-off-safe UART/debug paths; qualify memory and both clock networks.
3. Resolve sensor optical supply/assembly details, PMW LED_N unused-pin treatment and exact passive parts.
4. Merge one authoritative schematic and netlist. Tie arrow orientation to motor mapping and sensor alignment. Check all power domains and reset states together.
5. Place and route the complete board, prove frame/optical fit, obtain a real fabricator stackup and review RF, current, thermal, impedance and assembly constraints.
6. Complete whole-board ERC/DRC/parity and independent pin/footprint review. Export manufacturing and programming files from that exact checked revision.
7. Build the Betaflight target and direct sensor drivers, N6 boot/capture/model pipeline and recovery/update handling. No stock-driver or autonomy claim is implied.
8. Obtain a complete BOM/assembly quote. Bring up one of the four boards first and use its measurements to establish limits before repeating on the other three.

The four-unit record CSV deliberately starts every unit as **NOT BUILT / NOT TESTED**. A successful first-unit test will not automatically certify the other three. Record each serial's results and rework separately.

## 7. Cost and performance status

There is no verified complete cost, board mass, usable ESC current, minimum loaded cell voltage or flight-time figure for A4. Earlier partial component subtotals exclude large parts of the design and now contain at least one superseded capacitor choice. They must not be presented as an A4 build price.

AI consumption remains a measurement target. The chosen buffer and decoder already consume power before N6 computation, memory or conversion losses. Low-power firmware and model sizing must be measured with real inference/capture workloads, and the AI-off mode must be measured independently. The present design includes no trained visual or sensor model and no validated autonomous-flight behavior.

## 8. Sources and reproducibility

Each subsection contains its source register, generation scripts, editable files and validation reports. Full third-party documentation/code caches are excluded from the delivery ZIP; local KiCad library snapshots retain their notices. The designs and artwork were created for this project. Previous optional remote-ToF PCB work remains separate and is not required for the zero-front-head baseline.

[1] PixArt PMW3901MB-TXQT Rev1.40: https://wiki.bitcraze.io/_media/projects:crazyflie2:expansionboards:pot0189-pmw3901mb-txqt-ds-r1.40-280119.pdf

[2] Artery AT32F435/437 V2.30: https://www.arterychip.com/download/DS/DS_AT32F435_437_V2.30_EN.pdf

[3] Betaflight 2026.12.1 AT32F435G target: https://github.com/betaflight/betaflight/blob/2026.12.1/src/platform/AT32/target/AT32F435G/target.h

[4] ST STM32N6 DS14791 Rev11: https://www.st.com/resource/en/datasheet/stm32n657z0.pdf

[5] ST BootROM UM3234 Rev5: https://www.st.com/resource/en/user_manual/um3234-how-to-proceed-with-boot-rom-on-stm32n6-mcus-stmicroelectronics.pdf

[6] ST hardware guide AN5967 Rev7: https://www.st.com/resource/en/application_note/an5967-getting-started-with-the-hardware-development-for-stm32n6-mcus-stmicroelectronics.pdf

[7] Panasonic capacitor and catalogue: https://industrial.panasonic.com/ww/products/pt/os-con/models/6SVPC220MV ; https://industrial.panasonic.com/cdbs/www-data/pdf/AAB8000/AAB8000C256.pdf

[8] Panasonic land geometry: https://industrial.panasonic.com/cdbs/www-data/pdf/AAB8000/AAB8000COL10.pdf

[9] Silicon Labs EFM8BB51: https://www.silabs.com/documents/public/data-sheets/efm8bb51-datasheet.pdf
