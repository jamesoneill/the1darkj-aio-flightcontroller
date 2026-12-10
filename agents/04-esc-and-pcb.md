# ESC + PCB agent — first PR: full KiCad placement and routing

Scope: `esc/`, `integrated/07-four-esc.kicad_sch`, `mechanical/`, `integrated/footprint-resolution.csv`.

## Work
1. Replace all draft ESC FET/BB51 power stage assumptions with datasheet-backed choices working throughout the Li-ion voltage range. Check gate drive, PWM polarity for chosen Bluejay layout, switching and copper losses, bootstrap needs (if topology changes), regeneration and thermal limits.
2. Route the whole AIO (not just mechanics), with real antenna keep-outs, 1S current loops, regulator loops, clean gyro and GNSS ground, battery shunt and bulk capacitor, accessible motor pads, FRONT arrow and `the1darkj` silk.
3. Pick the smallest PCB envelope that passes component fit, clearance, BGA fanout, RF and power checks; 40x40x0.8mm six-layer is a starting envelope only.
4. Perform native KiCad ERC and DRC. Fix unresolved package footprints and library links. Clearly distinguish non-critical informational warnings from real faults.
5. Produce Gerbers/NC drill/CPL/BOM **only after** full routing, DRC and independent reviewer approval. Mark them prototype only; do not order anything.

## Acceptance
- Real fitted PCB file with all electrical footprints/routes and validated component orientation.
- Verified estimated mass and electrical/thermal budget; datasheet references and current derivations.
- No unsupported 5A continuous rating or unsafe Li-ion cutoff assertion.
