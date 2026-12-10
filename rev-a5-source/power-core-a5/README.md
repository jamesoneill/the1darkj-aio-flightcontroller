# the1darkj WHOOP AIO — Rev A5 power-core subsection

**Date:** 5 December 2026  
**Design basis:** Rev A4 branded mechanical outline and independent flight, sensor, vision and battery-entry circuits.  
**Status:** connected KiCad power-core **engineering subsection only**. **Do not order PCB fabrication from this archive.**

## What changed in A5

This revision adds a generated, editable KiCad power-core schematic, local symbol library, BOM candidates, a 77-pin connection table, net-name integration audit, source and verification reports, and a vector rail architecture preview. The previous Rev A4 KiCad mechanical artwork with the exact `the1darkj` silkscreen and FRONT arrow is retained without changing its geometry.

The new circuit connects two regulator candidates and the battery-voltage ADC network:

| Block | Candidate | Key proposal | Calculated nominal | Source |
|---|---|---|---:|---|
| Always-on flight rail | TI TPS63802DLAR, 10-pin DLA | 0.47 µH inductor; 511k/91k feedback; PFM (MODE LOW) | **3.308 V** | TI TPS63802 pin table and output equation |
| Analogue-video rail | TI TPS61023DRLR, six-pin DRL | 1 µH inductor; 680k/91k feedback; VIDEO_EN pulled high | **5.041 V** | TI TPS61023 pin table and 595mV typical reference |
| CVBS video buffer | Filtered branch of flight 3.3V | Ferrite bead + local 10 µF / 100 nF | Same as flight rail minus filter drop | Mapped to existing vision sheet `3V3_VIDEO` |
| Cell voltage measurement | 100k / 33k divider | RC filter to FC analogue input | **1.042 V** at 4.2V battery | Mapped to existing flight sheet `BAT_ADC` |

**These are calculations from nominal resistor values, not measured voltages or validated current capability.** The new design uses the existing input reservoir C601 (220 µF across VBAT/GND) from `power-entry/`. It must **not** be duplicated simply because the power core is its own sheet.

### Connections for 1S Li-ion

- **`VBAT`**: directly feeds four ESC power stages *once designed*; also feeds the new regulators and the ADC divider.
- **`+3V3_FC`**: provides uninterrupted supply to Betaflight/IMU, UART ELRS, GPS and the two downward sensors. It does not depend on companion AI enable.
- **`+5V_VIDEO`**: filtered supply intended for the analogue camera and 5.8 GHz VTX, with a 1A engineering target. The output current and ripple limit are **not yet proven**.
- **`3V3_VIDEO`**: low-voltage video-buffer supply already named by the Rev A4 video circuit. It is independent of N6 AI processor power-down.
- **`AI_EN`**: remains reserved for the separate STM32N6 power sequencer. Do **not** connect the N6 power domain to `+3V3_FC` as though it were a single-rail MCU.
- **`BAT_ADC`** matches the Rev A4 flight MCU pin assignment. **`CURR_ADC` is still unimplemented.**

The 5V video converter defaults **on** via a pull-up to VBAT; the optional video-disable transistor and gate resistors are DNP. This avoids the pilot's picture depending on AI or FC boot state, but the board still requires camera/OSD/VTX startup testing. The battery cutoff remains external/firmware-dependent; a converter continuing to work as the cell empties is **not** a battery safety feature.

### Power budget and battery feasibility

At an illustrative 5 V/1 A video load, 2.8 V battery and assumed 85% conversion efficiency, the boost would draw **2.10 A battery input**, excluding the flight rail, AI and all four motors. This is a sizing example only. The VTX and camera models, motor/prop load, battery mass and permissible peak current need to be selected before sizing the battery and supply connectors.

Rev A5 does **not** assert that the full board fits the 33 × 33 mm mechanical target. Two switching inductors, AI and its memory, four ESC bridges, GPS/ELRS RF and the underside optical windows must all be allocated and routed.

## Pin audits and limits

- **34 component positions:** 30 nominally fitted, four optional/DNP. For four prototypes, this subsection has 120 nominal placement instances, *additional* to the other circuit sections; it is not a full-board BOM.
- **77 schema-level pin connections** were checked against the generated schematic source and a netlist-intent graph. Pin numbers for both TI regulators were transcribed from the manufacturer’s HTML datasheets.
- The root S-expression files pass balanced-string/parenthesis checks, and the feedback ratios and ADC input range pass mathematical checks.
- **KiCad CLI is not installed in the available runtime. A native KiCad ERC/netlist export was not run for A5.** Do not confuse our static audit with KiCad ERC or physical hardware validation.
- The previous A4 design's KiCad-generated section reports remain preserved, but do not prove the new A5 power sheet or the complete board.

## Current integration blockers (not implemented in A5)

1. **Four ESC motor stages**: select power MOSFET topology, gate-drive margins from 2.8–4.2 V, BEMF/sense, Bluejay controller supplies, trace/fet thermal and motor DShot wiring.
2. **STM32N6 power**: rail sources and sequencing, reset, discharge, off-state UART/debug isolation, external-memory power and decoder supply.
3. **UART ELRS and GPS**: complete radio and GNSS schematics, oscillator/RF filters/antenna, EMC and antenna interference checks.
4. **Video, OSD and USB**: buffer is an existing connected section, but OSD, camera/VTX footprints, USB protection and 5 V output connector require completion.
5. **Power safety and measurement**: cell protection decision, reverse-polarity strategy, current-sense `CURR_ADC`, high-current copper and battery connector rating.
6. **Unified netlist/layout**: merge schematic sections, confirm pin mapping and model memory, make a true routed six-layer board, then run native ERC/DRC and fabrication checks.
7. **Firmware/prototypes**: compile a custom Betaflight target, sensor driver work, AI boot and fail-safe, then bench/flight qualification. No units ordered or assembled.

### Minimum first-article electrical test sequence

1. Feed the board through a **current-limited bench supply**, no props and no Li-ion battery, check polarity, supply sag and FC startup at 4.2 / 3.7 / 3.3 / 2.8 V.
2. Sweep FC and video loads separately. Record 3.3 V and 5 V voltages, ripple, switching spikes, temperatures and recoveries. Do not rely on the calculated nominals.
3. Check that pilot CVBS stays usable across AI power cycles. Check GPS and ELRS reception with VTX and motors active later, in a controlled environment.
4. Verify ADC scaling and current measurement once the shunt design is installed. Verify cell undervoltage alerts and a safe landing threshold.
5. Only proceed to ESC/motor, frame, tethered and then controlled hover tests after the complete system passes electrical, radio and safety review.

## Primary sources (manufacturer pages, accessed 5 Dec 2026)

- [TPS63802 product](https://www.ti.com/product/TPS63802), [pin table](https://www.ti.com/document-viewer/TPS63802/datasheet/GUID-12CA5050-60C7-40C7-934B-1594666BAC1B), [feedback equation/table](https://www.ti.com/document-viewer/TPS63802/datasheet/GUID-46E54CEA-0F22-4E33-BCAE-6204CF180FF0), [inductors](https://www.ti.com/document-viewer/TPS63802/datasheet/GUID-F7422E0A-05BB-4637-AD6B-5966F4C1EB20).
- [TPS61023 product](https://www.ti.com/product/TPS61023), [pin functions](https://www.ti.com/document-viewer/TPS61023/datasheet/GUID-8F939475-6E63-4AE2-82A0-BC01F15C970B), [reference voltage](https://www.ti.com/document-viewer/TPS61023/datasheet/GUID-199687B5-D357-4CC3-B0E6-8607701C), [inductors](https://www.ti.com/document-viewer/TPS61023/datasheet/GUID-A34BEC92-7E91-4F81-8DCC-8F777006ABE7).
- [Existing Rev A4 project](../README.md) includes the original branded board geometry and source registers.
