# Rev A7 engineering close-out — the1darkj WHOOP AIO

**Date:** 5 December 2026  
**Purpose:** Complete as much of the requested one-shot engineering pass as tools and available source permit, preserving the four-unit AIO requirement.  
**Decision:** **FABRICATION BLOCKED / NOT PRODUCTION READY**. Mechanical-only PCB, no native KiCad electrical/PCB checks, no assembled or flight-tested hardware.

## 1. The product as requested

A 1S Li-ion powered, small custom-frame brushless AIO with a real Betaflight flight MCU and four motor channels, UART ELRS, GPS receiver on the AIO, analogue video support, AI inference with onboard model memory and the pilot's *existing* camera shared by analogue buffer/decoder. A downward optical-flow sensor plus downward ToF provide ingredients for estimating relative ground velocity. Forward ToF optional DNP; other directional range sensors intentionally removed. Board styling displays `the1darkj` and an unambiguous FRONT arrow. Four units are the eventual prototype quantity, **not ordered**.

## 2. Changes made in Rev A7 over A6

1. **Removed SIX incorrectly overlapping schematic wires** by fixing the original Rev A5 power schematic generator: formerly combined VBAT/GND, +3V3/GND, +5V/GND, battery-voltage ADC/GND, and 3V3 video buffer/GND in local sections. These were real electrical-layout risks, not cosmetic errors. Regenerated the circuits and audited eleven electrical sheets.
2. **Removed TWENTY-NINE duplicate component reference designators.** The four-ESC source generator now emits 7xxx resistor/capacitor numbering, preserving its internal net checks, leaving every schematic component instance uniquely annotated.
3. **Added three complete *schematic-level sections***: 09-analogue-video (pilot-camera feed bypasses obsolete MAX7456 OSD to external VTX), 11-gnss (MIA-M10Q pin-level electrical draft, filtered 3.3V and passive antenna coax), 12-usb-swd (programming/recovery test pads).
4. **Made 20 deliberately unused MCU NC/DNC pins explicit.** A pin geometry audit found no unexplained pin gaps in the present schematic sections; this cannot prove electrical safety or actual symbol pin mapping.
5. **Proposed 40 × 40 mm mechanical envelope** with 25.5 × 25.5 mm hole pattern, visible FRONT arrow, `the1darkj` text and marked motor zones. This is a *mechanical-only netless PCB*, not a placed/routed design.
6. **Hardened the standalone AI-link C protocol**: CRC, age/sequence, safe-pilot flags and bounds; reran the existing host tests plus 100,000 generated mutations with sanitizers.
7. **Added host-tested downward optical-flow velocity estimation**, which combines flow counts, synchronized down range and gyro rates after mounting/calibration transforms. Invalid range, invalid quality, out-of-window timing and overspeed reject the estimate. Calibration constants are synthetic placeholders, not real PMW3901 calibration, and source is not integrated into Betaflight.
8. **Added deterministic offline build and evidence**: a single `python3 validation/run_a7.py` regenerates schematics/inventories/preview, runs 11-sheet geometry/pin audits, 29 interface checks and host C sanitizers; produces a JSON report. Source count is 344 schematic symbol instances (308 fit candidates / 4× 1,232 fit positions), NOT a qualified manufacturing BOM. Fit, power and weight are unproven.

## 3. Evidence and confidence

| Verification | Result | Meaning |
|---|---|---|
| Standalone generated schematic sections | 11 | Editable conceptual circuit hierarchy; not native KiCad ERC |
| Pin positions inspected | 998 | All addressed by wire/label/explicit NC in static script; symbol-vendor mapping not guaranteed |
| Wire segments inspected | 930 | Custom script found no same-sheet incompatible net-label collisions |
| Cross-sheet interface contracts | 22 / 29 pass | Seven missing entirely; checking name continuity only |
| Duplicate reference designators | 0 after correction | Prevents ambiguous BOM annotation in current sections |
| AI-link host tests | PASS | Tested framed protocol utility, not flight integration |
| AI-link 100,000 mutation tests | PASS | Fuzzer cases under ASAN/UBSAN; does not guarantee flight safety |
| Flow/ToF synthetic ground-velocity tests | PASS | Host computational safety tests with synthetic calibration |
| KiCad schematic native ERC | NOT RUN | Native executable not available; incomplete design |
| KiCad PCB native DRC | NOT RUN | The *only* PCB is a mechanical outline, with no copper |
| Native firmware / hardware | NOT BUILT | Zero prototypes or physical tests |

## 4. The seven unfinished interface contracts

- **ELRS UART into an actual radio section:** SX1280, a supported ESP MCU, matching/TCXO/crystal choices, PA/LNA if applicable, 2.4 GHz antenna, module firmware/boot and RF PCB layout are not implemented.
- **AI enable to supply sequencer:** safety-controlled power-gating interface absent.
- **AI reset, power-good and rail sequencing:** ST STM32N6 VDD and 1.8 V supplies, internal-SMPS interface, boot, reset, decoupling and brownout behaviour require complete pin-level design.
- **Flight-to-AI UART:** missing N6 CPU peripheral breakout.
- **AI-to-flight UART:** missing N6 CPU peripheral breakout.
- **AI QSPI flash interface:** N6 CPU pins have not been assigned or connected to existing flash section.
- **AI camera data bus:** TVP5150 parallel digital-video output has no verified STM32N6 pin-level capture/driver implementation.

These are material hardware blocks, not simply missing documents. Exposing a global label alone is not a valid solution.

## 5. Additional unresolved fabrication and safety gates

- Verify every vendor pin number and manufacturer-recommended land pattern (MIA-M10Q, EFM8BB51, STM32N657 BGA, MOSFETs, TVP5150, connectors). Several current references are DRAFT or lack footprints. The consolidated inventory flags 25 symbols without footprints, 10 unvalidated/missing local-library refs and 6 explicitly DRAFT references. Some are nonfitted or internal interface symbols, but a true CPL still cannot be generated.
- Finalize the full schematic and run native KiCad ERC; formally disposition warnings. Verify ground topology, Li-ion undervoltage, reverse polarity/transient, ESD, **battery cap across BAT+ and BAT−**, ripple, boot and AI shutdown isolation.
- Prove BB51/Bluejay DShot pin mapping, VDD and logic levels, P-MOS high-side reset safety, deadtime, back-EMF dividers, switching loss, continuous/burst currents, and motor phase temperature. No 5 A channel rating is approved.
- Prove integrated GPS+ELRS antenna coexistence and receiver sensitivity with ESCs, 5.8 GHz VTX, AI and regulators active. GNSS can fail indoors; no assumption that GPS solves room navigation.
- Validate single-camera analogue video buffering/termination, 5V VTX power at lowest cell voltage, TVP5150 PAL/NTSC bus and AI acquisition latency. The legacy analogue OSD is deliberately omitted.
- Component place all 344 symbol positions (and remove nonphysical interface symbols) on the 40mm target, check airflow, gyro position, 220uF component height, battery retention and optics underside clearance; then route power, controlled-impedance RF and high-speed buses on an adequately specified stack-up. The 25.5mm mounting pattern must be checked against the actual frame and propeller path.
- Build and flash Betaflight target, configure Bluejay ESCs, ELRS, GNSS, camera capture and sensor drivers, validate mandatory manual override and bounded AI assistance. Standalone C code is NOT a flying autopilot.
- Export Gerber, fabrication drills, stack-up drawing, complete approved BOM and assembly centroid files *only after native ERC/DRC*. Manufacture a first article, perform staged battery/thermal/RF/propless tests, tethered hover, failsafe and landing tests, then the other three units; record results before any production claim.

## 6. Engineering release sequence (no hidden future work)

1. **Electrical freeze:** select qualified current-rated components; complete absent schematic blocks and all 29 interface contracts; resolve unique reference designators; native ERC clean.
2. **Layout freeze:** complete actual 40mm AIO placement/routing, impedance stack and antenna design; native DRC clean; mechanical/copper/thermal simulations and approvals.
3. **Prototype production:** place a verified 4-board PCB+PCBA order, inspect reflow and open/short tests on a first article. The spreadsheet/inventory is a *preliminary estimate*, not an order-ready BOM.
4. **Engineering validation:** first article pass without props, then controlled flight envelope; verify Li-ion power and lost radio/AI failsafes; capture measurable evidence for P1-001..004.
5. **Release:** only after all gates pass and safety margins are documented. No such evidence is present in this package.

## 7. Primary vendor/repository starting points

- Betaflight current manufacturer design guidance: https://betaflight.com/docs/development/manufacturer/manufacturer-design-guidelines
- ST STM32N6 power reference and internal SMPS: https://www.st.com/resource/en/application_note/an5967-power-supply-management-for-stm32n6-microcontrollers-stmicroelectronics.pdf
- u-blox MIA-M10Q integration manual: https://content.u-blox.com/sites/default/files/documents/MIA-M10Q_IntegrationManual_UBX-21028173.pdf
- Bluejay firmware and ESC pin-layout source: https://github.com/bird-sanctuary/bluejay
- ST VL53L1X sensor: https://www.st.com/resource/en/datasheet/vl53l1x.pdf
- TI TVP5150AM1 video decoder: https://www.ti.com/product/TVP5150AM1

The electrical drawings and audit scripts here are engineering deliverables, not certifications or guarantees. No PCB manufacturer has reviewed the package; no order was placed.
