# RF/GNSS/ELRS agent — first PR: integrated UART ELRS

Scope: `rf/`, `integrated/11-gnss.kicad_sch`, new RF schematic sheet and associated footprints.

## Work
1. Implement a *real* integrated UART ExpressLRS-compatible 2.4 GHz receiver, selecting an upstream-supported MCU+RF chipset/firmware target; no unsupported bare SPI receiver. Validate antennas, matching network and crystal with reference layouts.
2. Avoid RF detuning from 1S power/ESC switching. Plan separate 2.4GHz and GNSS antenna locations on a tiny frame; check RF keep-outs and ground continuity.
3. Review MIA-M10Q receiver, coax and patch/ground-plane specifications and GPS UART timing. Specify GNSS active/passive antenna choice accurately.
4. Build/flash upstream ELRS firmware target, or clearly mark the required custom target patches and blocked verification.
5. Assess radio coexistence, link failsafe and conducted/radiated testing; never assert RF compliance without real testing.

## Acceptance
- KiCad RF schematic with actual parts/footprints, layout constraints and source citations.
- Buildable ELRS target config and receiver UART connection to Betaflight, or a draft PR with exact blocker.
- Mass, current draw and battery voltage limits included; no misleading range claims.
