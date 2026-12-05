# the1darkj WHOOP AIO — Rev A6 engineering hand-off

**Date:** 5 December 2026  
**Prototype quantity:** FOUR integrated AIO PCBs, one board per custom whoop frame  
**Electrical objective:** 1S Li-ion, maximum practical power efficiency, Betaflight and UART ExpressLRS  
**Decision:** **HOLD FABRICATION.** Schematic sections are useful and repeatable, but PCB, firmware and hardware are not production-complete.

## What is preserved from the user-approved decisions

- Single AIO circuit board, not an AI add-on mezzanine. Custom prop-guarded frame is allowed.
- Black solder-mask, white artwork, gold solder pads, large **FRONT** arrow aligned with camera, **the1darkj** silkscreen, identifiable serial number.
- AT32F435 flight MCU for Betaflight, separated from AI MCU; UART 2.4GHz ExpressLRS to preserve link if AI stalls.
- 1S Li-ion motor supply directly connected to battery through current monitor, 3.3V logic buck-boost, 5V analogue camera/VTX boost; positive smoothing capacitor across `VBAT` and `GND` after high-side shunt.
- Existing forward analogue FPV camera tapped through video buffer/decoder into STM32N657 AI. Analogue pilot path should remain live if AI goes off. No second AI camera by default.
- One downward PMW3901 optical-flow sensor with optics + one downward VL53L1X ToF rangefinder. Optional forward ToF is **not populated**. No side/rear/up range heads.
- GNSS receiver on PCB and sky-facing antenna on canopy connected by 50-ohm coax. GPS not intended for indoor position.
- 32MiB external flash for proposed models and recovery. Do not assume a model actually fits RAM/accelerator until compiled and profiled.

## Actual changes in A6

| Section | Real output | Honest limit |
|---|---|---|
| Four 1S BLHeli/Bluejay-like ESCs | Source-connected KiCad ESC sheet with 4 EFM8BB51, 24 MOSFETs, gate networks, BEMF nets, 12 motor-phase pads, C2 programming pads, BOM and detailed pin-to-net intent table | No native ERC, switching validation, thermal signoff or compiled firmware; 5A per motor **not approved** |
| Current sense | Added pin-level KiCad INA180A3 and a proposed 1mΩ high-side shunt feeding `CURR_ADC`; battery-pad net renamed `BAT_CELL` exclusively at J601 plus connection to shunt | Shunt part and Kelvin layout unselected; 2W is a component proposal, not a measured safe motor current |
| Integrated project | 8 editable KiCad schematic sections, common global labels, deterministic regeneration scripts, integration report | Matching labels are **not** native electrical-rule checks or proof that active ICs have valid wiring |
| RF & GPS | Pin-level UART interface assignment document | Both physical radio circuits, RF matching and antennas remain missing from KiCad |
| AI | Auditable protocol C library + tests and AI power sequencing requirements | No runnable STM32N6 inference firmware, no multi-rail sequencer or MCU hardware built |
| Mechanical | Updated 40×40mm functional-zone feasibility drawing; original 33×33mm branded mechanical project retained | 40mm is not a routed PCB or a manufacturing approval |
| 4-unit builds | Planned component quantities and 92 prepopulated **NOT_RUN** unit test rows | No purchases or PCBs built |

### The central AIO KiCad entry point

`integrated/the1darkj-whoop-aio-a6.kicad_sch`. Open this schematic with its 8 child sections, after extracting the whole directory preserving relative paths. The project-local `sym-lib-table` / `fp-lib-table` point to bundled reference libraries. The footprint-resolution report shows outstanding custom footprint references. `integrated/build_project.py` deterministically rebuilds the child sheets from sections without touching the archived Rev A5 source.

### Net power architecture

`BAT+ pad (J601/2)` → `BAT_CELL` → `R801 (nominal 1mΩ current shunt)` → `VBAT` → battery reservoir C601/C602/C603 to GND and four motor bridges. From VBAT, independent buck-boost 3.3V flight power and boost 5V video power feed their relevant subsystems. Regulator enable, battery brownout, current sense and ripple need actual hardware qualification.

The INA180A3 SOT23 pinout A is checked: `1=OUT→MONITOR_OUT`, `2=GND`, `3=IN+→BAT_CELL`, `4=IN−→VBAT`, `5=VS→+3V3_FC`. It drives `CURR_ADC` through an RC filter. Illustrative 20A gives 20mV shunt and about 2V amplifier output, and 0.4W resistor loss before temperature effects. The supplier recommends Kelvin routing. This does **not** mean the battery, shunt, PCB or motor can tolerate 20A.

The 220uF low-ESR capacitor is *across* supply and ground, never in series with the power path. Its 6.3V nominal rating cannot substitute for measuring inductive spikes. Layout should place it near battery entry and ESCs.

### Why the 33mm board is not approved

Fitting an 8×8mm VFBGA142 AI processor plus its routed breakout, 32MiB flash, parallel video decoder, buffers, multiple sequenced AI rails, AT32, four discrete motor power stages, two radios and their RF keep-outs on a 33×33mm board is a high integration risk. I made a **40×40mm study** keeping the original **25.5mm mounting pitch** for the custom frame, but the sketch's blocks are symbolic and some tentative zones could conflict with physical holes after real placement. Real component routing on a multicopper-layer stack and optical clearance proof are mandatory. The STM32N6 will likely force HDI/via-in-pad cost or package/layout compromises; confirm with fabrication DFM before price claims. The original 33mm artwork is retained and can be revisited.

### MOSFET thermal warning

Candidate high-side AO3401A has 85mΩ maximum at VGS=-2.5V, and low-side IRLML6244 27mΩ maximum at VGS=+2.5V (reference test conditions). A simplistic *single simultaneously conducting P+N path* at 2A dissipates about **0.448W**, at 3A about **1.008W** before switching and hot-RDSon effects. Real BLDC phase commutation, PWM duty, copper spreading and thermal cycling differ. These figures are screening calculations, not measurements. Please don't select 5A continuous for a motor from device marketing ratings. `validation/esc-loss-screening.csv` contains illustrative points.

### AI power and reliability

The STM32N6 cannot run from `+3V3_FC` alone. ST's AN6000 specifies multiple power domains including core around **0.81/0.89V**, **1.8V** domains, **3.3V** main/IO, dependencies on `PWR_ON` and safe power-down. A partially implemented 1.8V buck exists from Rev A5, but a complete N6 internal-SMPS hookup, main/aux power sequencing, output discharge and isolation are still absent. Do **not** populate the AI MCU without finalizing and simulating power sequencing and verifying it against ST's current datasheet/application notes.

The protocol host tests do not grant AI any motor-control authority. They enforce message integrity, timestamps, assist mode/RC/failsafe gating and advisory limits; actual Betaflight driver, UART isolation, control mixer and handover remain a future implementation requirement. The default hardware must boot, stabilize and maintain ELRS control with AI off or stalled. Pilot camera path must remain usable during AI resets.

### Betaflight and sensor driver caveats

AT32F435 is officially supported by Betaflight 4.5+. This custom PCB still needs a new board target with correct pins, DMA resources, gyro, OSD and motor mapping; no firmware binary is produced here. Stock Betaflight does not simply treat a bare PMW3901 SPI sensor or bare VL53L1X range IC as a ready position-hold system. The sensors require drivers or a proven bridge and proper fusion with the gyro, altitude and usable floor texture. Indoor GPS remains unreliable. The user-requested one-camera analogue tap requires correct BT.656 capture and field processing; no compiled vision model is present.

## Static audit results (no native KiCad tool installed)

- **8** schematic sections with **867** global label occurrences and **25** distinct nets named in multiple sections.
- **12 of 27** explicit interface groups have the required labels on the expected sheets. **15 groups have gaps**, including UART ELRS/GNSS, OSD, USB and AI control rails. See `validation/interface-gates.csv`.
- **168** ESC component entries, of which **152** default fitted, including 4 ESC MCUs and 24 FETs; checks for phase separation, gate off-state and four DShot nets pass.
- High-side current monitor now matches the flight ADC and upstream battery net in the integration audit.
- `firmware/test_ai_link.c` builds and passes host gcc tests, including maximum payload, frame corruption, stale timestamp, wraparound, lost RC and duplicate/replayed sequence.
- **9 of 27** unique footprint references are unresolved locally or require a standard KiCad system library. `integrated/footprint-resolution.csv` gives specifics.
- **Native whole-board KiCad ERC: NOT RUN. Native PCB DRC: NOT RUN.** The only PCB is the legacy **netless mechanical template**. There is no merged, routed integrated PCB, Gerber, drill or pick-and-place file.

### Critical blocked release gates

1. Finish pin-accurate 2.4GHz ELRS and M10 GNSS PCB sections with RF matching, clocks, antennas, reset/boot programming and low-noise supplies.
2. Complete the 4× power bridge exact footprints, gate drive / switching timing qualification, input current sensor temperature rating and motor phase copper.
3. Implement 32MiB QSPI NOR approved replacement part and all N6 supply rails, internal SMPS, power supervisor and UART isolation; verify BT.656 bus timing.
4. Add analogue OSD and video routing, VTX controls, ESD/USB protection and safe USB/battery OR-ing if required.
5. Finish current complete schematic with actual KiCad ERC=0 errors, exact board target and audited pin/DMA map; separate net names are not equivalent to this result.
6. Route the PCB with controlled 50-ohm RF traces, impedance stackup, stitching/return paths, HDI evaluation, thermal copper and clean analog video, and meet PCB DRC+assembly DFM.
7. Build and flash official Bluejay (correct BB51 layout), original Betaflight custom target, ELRS receiver firmware and STM32N6 inference application. Test **no propellers** at initial bring-up.
8. Validate 1S Li-ion power, brownout, current, thermal, GPS fix, ELRS range/failsafe, analogue pilot image with AI off, flow quality, camera frames/model performance, manual takeover, and controlled hover for all four serial numbers.
9. Finalize manufacturer-approved BOM/CPL/Gerber/drill outputs and obtain assembler quote with parts availability/yield analysis. Only then authorize fabrication/order of four units.

### Sources / source of truth (upstream docs)

- Betaflight manufacturer guide: https://betaflight.com/docs/development/manufacturer/manufacturer-design-guidelines
- Silicon Labs QFN20 datasheet: https://www.silabs.com/documents/public/data-sheets/efm8bb51-datasheet.pdf
- Bluejay BB51 mapping: https://github.com/bird-sanctuary/bluejay
- u-blox M10Q integration: https://content.u-blox.com/sites/default/files/documents/MIA-M10Q_IntegrationManual_UBX-21028173.pdf
- ST STM32N6 power note AN6000: https://www.st.com/resource/en/application_note/an6000-how-to-build-the-discrete-power-supply-for-stm32n6-mcus-stmicroelectronics.pdf
- INA180 latest pinout: https://www.ti.com/lit/ds/symlink/ina180.pdf
- ELRS open RF reference: https://github.com/AnyLeaf/elrs-hardware

## Fabrication disposition

**Rev A6 = engineering-design source package. Not a validated manufacturing release, not a quoted or ordered PCB, and not four flying aircraft.** We intentionally keep every blocker visible, so the next engineering pass cannot accidentally place an order on a netless board.
