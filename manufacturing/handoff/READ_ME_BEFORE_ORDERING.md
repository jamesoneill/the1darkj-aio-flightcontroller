# the1darkj WHOOP AIO — pre-fabrication handoff (Rev A9)

**NO BOARD MAY BE ORDERED FROM THIS PACKAGE.** User's target is a four-unit FIRST-ARTICLE electronic prototype batch, not production/airworthiness approval. Status is a **HOLD** due to an unfinished board.

## Current source state / what actually exists

- Rev A8 mechanical PCB at `mechanical/the1darkj-rev-a8-40mm-frame.kicad_pcb` is **an outline only** (4 mounting holes, no signal footprints, 0 copper tracks, 0 electrical nets); the legend `the1darkj`, FRONT arrow, 25.5 mm mount target and 40 mm perimeter are conceptual.
- Eleven editable **draft** schematic sections exist, but no complete STM32N6 processor/rail-sequencing circuit and no integrated ExpressLRS RF schematic; no fully unified electrical PCB.
- Baseline fitted BOM contains **309** refdes. **17** fitted instances have blank footprints, **6** have draft footprints, and **10** have explicitly missing/unvalidated library references (overlap with the six drafts). These are not necessarily the only manufacturing defects.
- This session cannot run `kicad-cli` in its container. **No native ERC/DRC was claimed**, no Gerbers/Excellon/CPL were generated, no firmware was flashed or physically tested.
- `component-disposition.csv` lists every fitted symbol and its review state. It is NOT a purchase BOM: exact manufacturer and supplier part numbers must be entered and independently verified. Do not send it as a supplier BOM.

## Engineering decisions to retain

- Flight microcontroller: AT32F435 and dedicated gyro SPI (Betaflight-supported design pattern). Keep flight/controller/ELRS operating when AI is off.
- AI candidate: STM32N657Z0H3Q, **8 × 8 mm VFBGA142, 0.5 mm pitch**. Multi-rail power, BGA escape, memory/camera pinmux, boot and programmer are not resolved. ST AN5967 advises multi-layer PCB and proper ground/power planes. The on-chip SMPS is a candidate **only when its actual inductor, capacitors, supply pins and startup sequence have been verified against ST's reference**.
- ELRS candidate approach: upstream compatible serial CRSF receiver using ESP8285 + SX1280. A public reference is AnyLeaf's *single-radio receiver* under MIT: https://github.com/AnyLeaf/elrs-hardware . **Reference isn't a drop-in**: antenna/matching and coexistence need redesign and validation for the ESC/GNSS board.
- Power: 1S Li-ion, FC independent buck-boost supply, VTX/camera independently regulated; input bulk reservoir capacitor **across + and -**, not in series. The 5A per motor and Li-ion low-voltage limits require measurement and cell-specific qualification.
- Camera: one analogue FPV camera split by buffer; AI gets digital frames via decoder. Pilot video must not rely on STM32N6's power state. No extra digital camera.
- Sensing: only downward optical flow + downward ToF fitted; forward ToF pads are optional DNP. Avoid five additional range sensors.
- Weight: 0.8 mm six-layer PCB and 40 × 40 mm are *design targets*, not a proven placement. Do not sacrifice gyro/GNSS/RF signal integrity to force the outline.

## Required before user can order a four-board PCB + assembly batch

1. Finish the integrated 2.4 GHz ELRS electrical/RF design (source-supported CRSF UART receiver), full STM32N6 BGA + memory/analog camera pinout and validated power sequencing. Produce complete normal/sleep/boot current budgets.
2. Resolve every fitted footprint against selected MPN land pattern. Select and source genuine components; verify solder stencil, 0.8 mm six-layer stack, min trace/via drill and whether BGA requires HDI/filled vias.
3. Place all fitted components, separately validate camera/ToF aperture, gyro isolation, GNSS antenna and RF keepouts, motor bridge thermals, battery polarity and capacitor clearance; complete **electrically correct PCB routing** and netlist parity.
4. Run native `kicad-cli sch erc` and `kicad-cli pcb drc --schematic-parity` with no blocking findings, retain full reports, resolve manufacturer-sensitive thermal/impedance/current constraints.
5. Build exact Betaflight config for assigned AT32F435 pins (timer/DMA mapping), ELRS target, four Bluejay ESC images, STM32N6 boot/inference firmware, and record compiler versions/commit hashes/SHA256.
6. Assemble supplier-facing reviewed BOM/XY pick-and-place/stackup/paste drawings and confirm parts available and quantity including spares. Obtain an **independent pre-fab engineering review** of this exact CAD revision and BOM.
7. Only after (1–6), run `python3 scripts/pre_fab_gate.py --export`. It will refuse unless native checks, matched fitted parts, firmware and reviewer evidence pass. Its outputs are intended **only for first-article prototypes**.

## After fabrication (user will arrange first-article tests)

Test P1-001 before powering P1-002–P1-004. With props removed: inspect short circuits, polarity, isolation, USB, reset and all rails; confirm shared camera still works if AI is off; flash and verify receiver/GNSS/sensors; scope 1S hot-plug and ESC transients, test temperature, motor direction, DShot and ELRS failsafe. Follow the staged `manufacturing/a7-first-article-test-plan.md` for flight/hover checks and record test equipment/conditions. **Never assume successful static checks equal a safe-to-fly product.**

## Sources

- ST STM32N657Z0 product/package: https://www.st.com/en/microcontrollers-microprocessors/stm32n657z0.html
- ST power guidance: https://www.st.com/content/st_com/en/technical-documents/an6000-how-to-build-the-discrete-power-supply-for-stm32n6-mcus-stmicroelectronics.html
- Betaflight supported boards/hardware design: https://betaflight.com/docs/development/manufacturer/manufacturer-design-guidelines
- Betaflight target config: https://betaflight.com/docs/development/manufacturer/creating-configuration
- AnyLeaf ELRS hardware (MIT): https://github.com/AnyLeaf/elrs-hardware
- KiCad CLI: https://docs.kicad.org/9.0/en/cli/cli.html
