# Power + AI agent — first PR: AI power/boot implementation

Scope: `integrated/02-regulated-power.kicad_sch`, `integrated/06-vision-memory.kicad_sch`, `integrated/05-camera-tap.kicad_sch`, `firmware/eco_power.*`, `optimization/`.

## Work
1. Select final STM32N657 package based on physical pinout, camera capture, quad-SPI flash capacity, and supply constraints. Document incompatible pin alternatives and memory mapping.
2. Implement complete processor power circuitry (including NPU/core and I/O rails, sequencing, filtering, reset, programming and power-off isolation), based on the exact ST reference design and datasheet. No schematic placeholders described as complete.
3. Make analogue CVBS tap fail-independent of AI power state. Validate 75Ω terminations, buffer drive capability, ground, impedance, decoder digital interface and camera supply option.
4. Calculate regulated load/current at Li-ion endpoints; identify power peaks. Reduce idle power through controlled AI gating without losing FC/ELRS/FPV.
5. Compile/host-test state machine for AI power, with brownout, reset and receiver-failsafe cases. Hardware is **unvalidated** until measured.

## Acceptance
- Pin-level connected KiCad circuits and correct symbols/footprints; peer-reviewed electrical calculations, KiCad ERC and draft BOM.
- Measured or labeled *modeled* rail currents, voltage tolerance and temperature, with references.
- Offline tests pass; no new output path that can disable pilot video on an AI fault.
- Mark PR draft if power sequence or BGA escape cannot be validated.
