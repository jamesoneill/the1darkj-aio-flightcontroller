# U701–U704 · EFM8BB51 QFN20 land review · issue 16

**Provisional geometry only. All four ESCs remain on hold.** At integration commit `799d5009ec444fe2f5e7eec90215554fade3b19b`, the four symbols request `The1DarkJ_ESC4:EFM8BB51_QFN20_EP` without a matching footprint library in the B0 project. The part number, terminal numbering and ground paddle agree with the manufacturer. The neutral voltage used for commutation remains an electrical blocker.

## Manufacturer inputs and drawing choices

[Silicon Labs EFM8BB51 rev 1.1, table 2.1](https://www.silabs.com/documents/public/data-sheets/efm8bb51-datasheet.pdf#page=3) identifies EFM8BB51F16G-C-QFN20 as the 16 KB, −40 to +85 °C part. [Figure 6.1 and table 6.1](https://www.silabs.com/documents/public/data-sheets/efm8bb51-datasheet.pdf#page=44) give the **top view** and name the centre connection GND. The schematic assigns this connection number 21. Pins 3 and 12 are also GND. [Package dimensions and land pattern, tables 7.1–7.2](https://www.silabs.com/documents/public/data-sheets/efm8bb51-datasheet.pdf#page=54) specify a 3.00 mm square package, 0.80 mm maximum height and four distinct corner contacts.

| Feature | KiCad geometry in mm, viewed from above |
|---|---|
| Pin one | Upper left at (−1.25, −1.25), marked by an assembly chamfer and a legend dot |
| Corner pins 1, 6, 11 and 16 | 0.30 square, midpoint of 0.25–0.35 allowable range. Centres at ±1.25 on each axis |
| Edge pins 2–5, 7–10, 12–15 and 17–20 | 0.30 wide by 0.90 long. Four per edge on 0.50 pitch, row centres ±1.55, along-edge offsets ±0.75 and ±0.25 |
| Ground paddle 21 | 1.80 square copper at the origin. Package terminal nominally 1.70 square |
| Courtyard | Project allowance of 0.25 past the outermost copper, giving 4.50 square |

[Table 7.2 notes](https://www.silabs.com/documents/public/data-sheets/efm8bb51-datasheet.pdf#page=57) specify 0.060 mm minimum mask expansion on every side. The candidate uses this nominal amount. Perimeter paste is 1:1. Four 0.75 mm square paste openings at (±0.475, ±0.475) produce a 0.95 mm pitch and 69.44% nominal central coverage. Confirm the 0.125 mm stencil thickness, aperture release, finished mask clearance, voiding, paddle heat path and via treatment with the assembler.

KiCad 10.0.8 loaded 21 rectangular pads and four filled centre apertures. Of 210 pad pairs, 36 have the minimum nominal copper gap of 0.200 mm, exactly the project clearance. Two 0.060 mm expansions leave **0.080 mm nominal mask web** before fabrication tolerances. [JLCPCB's capability table](https://jlcpcb.com/capabilities/pcb-capabilities) lists a 0.10 mm soldermask bridge and separately specifies 0.13 mm minimum *pad spacing* for black mask on 1 oz copper. Meeting the pad spacing does not establish a manufacturable 0.080 mm web. Obtain artwork-specific confirmation including alignment tolerances. Do not reduce the specified mask clearance to force a pass.

## Electrical cross-check

All 84 native KiCad XML endpoints agreed with the package pin identities and the four channels in `esc/esc4-netlist-intent.csv`. Pins 2, 7, 15 and 16 are unused GPIOs in this circuit. Pins 5 and 6 provide C2 access. Pin 17 is DShot, pins 19, 1 and 20 sense phases A, B and C, and pin 18 provides the comparator reference. A correct pin map does not establish commutation or power integrity.

The XML still connects each 33 kΩ/10 kΩ neutral divider to VBAT and each of the twelve matching phase dividers to its phase terminal. In the ideal midpoint case, the divided floating phase is 5/43 of VBAT while the divided reference is 10/43 of VBAT. Their difference is −5/43 of VBAT. This reproduces the concern in `esc/bluejay018/README.md`. The footprint leaves that circuit unchanged. Resolve the reference circuit, switching sequence, transient response, supply limits, reset states and dead time before motor testing. Complete placement, routing, thermal review, mass and flight-energy measurements all remain open.
