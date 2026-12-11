# Rev B0 — STM32N657Z0H3Q AI processor electrical integration (work in progress)

**Release status: NOT APPROVED.** This is a first physical-ball-level connection sheet with candidate passives, **not** an approved schematic, completed power sequencer, routed AIO or hardware design passed by KiCad ERC/DRC.

## Implemented in this change

- Full **142-ball** VFBGA142 symbol built from LibrePCB `stm-db` exact N657Z0HxQ map, [pinned commit `6f8736f`](https://github.com/LibrePCB/stm-db/blob/6f8736f325b1fef9f3e84a2f59325a990896a56a/data/STM32N657Z0HxQ.json); origin and MIT licence are embedded.
- `integrated/13-ai-n657-bga.kicad_sch`: 142 ball nets/explicit NCs, 0.9 µH *candidate* core SMPS inductor, 4 × 15 µF *candidate* VDDCORE reservoir, 4.7 µF V08CAP and local decouplers. AON/PMU/analog/USB/CSI rail names kept separate where sequence or exact voltage has not been verified.
- Distinct pin assignments: DCMIPP 8-bit camera bus + clocks/sync, XSPIM Port 2 quad NOR, USART3 to Betaflight AI UART, SWD debug. `VDDIO3` is assigned to a 3.3 V auxiliary bank to match the **existing 3.3 V W25Q256JV prototype flash**. **This requires confirmation of VDDIO3 voltage range/IO mode against selected silicon boot configuration before PCB signoff**; never fuse 1.8 V settings without a formal OTP review.
- Local `the1darkj-RevB0-AI.pretty` STM32N657 142-ball **DRAFT** placement footprint generated from the package's 0.5 mm ball grid. **0.25 mm PCB land size is a trial assumption and NOT signed off.** Geometry must be checked against ST B0GM recommended land pattern, fabrication tolerances, paste/mask and via-in-pad process.
- `mechanical/DRAFT-rev-b0-bga-placement-study.kicad_pcb` puts that footprint at the existing AI region, purely for fit review: **no nets or copper tracks**, not a production PCB.
- Seven independent host tests cover ball count, unique pad positions, ALT peripheral pin separation, expected power nets, symbol accuracy, zero geometrical wire conflicts and release interlock.

## High-priority work still required (BLOCKING)

1. **AI power sequencing (not designed)**: ST AN5967 requires `VDD`, `VBAT`, `VDDA18AON` to be available first. A separate sequenced/buck-boost/enable/active-discharge design must be developed for single-cell Li-ion down to the chosen cutoff; then supplies for other domains and SMPS input. The current `1V8_AI_AON` net has no verified dedicated regulator. Confirm `PDR_ON`, `BOOT0`, `NRST`, `PWR_ON` behaviour and exact start-up/shutdown state machine. AI/decoder power-off must never pull the pilot video, FC, ELRS or downward sensors down. In particular, only the AI branch may be switched.
2. **Internal SMPS**: choose rated 0.9–1 µH inductor with adequate saturation/transient margin and properly derated capacitors. Confirm `VLXSMPS`, `VFBSMPS`, `VDDCORE` circuit using ST AN5967 Rev 7. The drawing is a candidate, not an approved power design. `VDDCORE` needs a measured switching/thermal budget.
3. **Unresolved PHY**: `VDDCSI` remains `AI_CSI_SUPPLY_REVIEW`. The analog FPV decoder uses parallel DCMIPP, not the CSI-2 PHY. Review manufacturer's **unused PHY supply termination** before finalising (do not assume NC is acceptable).
4. **Full camera decoder and boot flash**: verify actual TVP5150AM1 output voltage/timing, pixel format and PAL/NTSC field handling; select active-production NOR replacing the W25Q256JV NRND prototype and validate the boot ROM JEDEC/commands, voltages and quad-enable status.
5. **Mass, EMC and PCB fit**: the 40×40 mm outline is **not electrically placed or routed**. Verify BGA escape feasibility, decoupling proximity, analog video trace noise, RF antenna isolation, high-current motor losses, six-layer stack-up and thermal hotspots, then KiCad ERC/DRC; no Gerbers before this.
6. **Firmware**: build and flash the exact STM32N6 bootloader, digital parallel decoder capture, NPU model, UART AI protocol with bounded guidance; build Betaflight board target and all four ESC/ELRS firmwares.
7. **Safety validation**: prove FC can continue manual stabilization during AI reset, brownout, lock-up or removal; bench motor PWM, RF coexistence, current and heat; physical first-article testing is the user's next step **after** fabrication approval.

## Sources

- ST, [DS14791 STM32N657 datasheet](https://www.st.com/resource/en/datasheet/stm32n657i0.pdf) Rev 11 (2026), including VFBGA142 package and supply schemes.
- ST, [AN5967 hardware development](https://www.st.com/resource/en/application_note/an5967-getting-started-with-hardware-development-for-stm32n6-mcus-stmicroelectronics.pdf) and [AN6000 power circuits](https://www.st.com/content/st_com/en/technical-documents/an6000-how-to-build-the-discrete-power-supply-for-stm32n6-mcus-stmicroelectronics.html).
- LibrePCB `stm-db` exact pinned pinout: https://github.com/LibrePCB/stm-db/blob/6f8736f325b1fef9f3e84a2f59325a990896a56a/data/STM32N657Z0HxQ.json; MIT license included in this repo.

Run `python3 validation/run_b0_ai.py` and `python3 validation/run_a8.py`. Successful host tests **never approve fabrication**.
