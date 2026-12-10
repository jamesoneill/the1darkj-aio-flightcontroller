# Rev A5 — 5 December 2026

Base: Rev A4 mechanical/orientation template, branded `the1darkj`, and connected independent electronic subsections. No A4 native file modified for this extension.

## Added

- `power-core-a5/`: native standalone KiCad rail design and generator.
- `power-core-a5/`: connection table, prototype BOM, net-contract report, cross-section audit and verified numerical calculations.
- `power-core-a5/`: dark/gold power-architecture SVG and PNG with FRONT arrow.
- `integration_a5.py`: net-name agreement tests between existing Rev A4 sections and the new power sheet.

## Corrected during integration

- Battery ADC net is **`BAT_ADC`**, matching the flight-controller pin assignment.
- Existing CVBS buffer supply named **`3V3_VIDEO`** now has a proposed filtered source from the flight supply.
- The battery reservoir remains **220 µF in parallel at VBAT/GND** and is not doubled in the new BOM.
- Marked video-disable circuitry DNP by default so the video supply does not require AI or flight application startup.

## Scope and blockers

Still no unified main electrical netlist, 4× ESC channels, AI power sequencer, radio/GPS RF, routed PCB, KiCad A5 ERC/DRC or prototype measurements. No purchase or fabrication released.
