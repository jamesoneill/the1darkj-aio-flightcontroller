# Nuron Rev B0 · U1301 package and HDI escape

13 December 2026 · [Issue 16](https://github.com/jamesoneill/the1darkj-aio-flightcontroller/issues/16) · Dimensional review only. Fabrication remains blocked.

## What the manufacturer confirms

- [STM32N657Z0 product information](https://www.st.com/en/microcontrollers-microprocessors/stm32n657z0.html) identifies STM32N657Z0H3Q as VFBGA142. [ST DS14791 Rev 11](https://www.st.com/resource/en/datasheet/stm32n657z0.pdf), Fig. 7 p. 81, supplies the top-view 15 × 15 grid. A1 is upper left. A4 and C3 are real NC balls. The other 83 blank grid positions have no balls. An independent transcription in check_land.py checks package locations and pin names, ignoring parenthesised functional aliases. Keep board coordinates distinct from the corner-forward frame orientation.
- DS14791 §6.2 pp. 243–245, B0GM Fig. 67 and Table 132, gives the 8 × 8 mm body, maximum 1.00 mm package height, 7 × 7 mm outer ball-centre span, 0.50 mm pitch and 0.50 mm nominal edge offsets. Dimension b is **ball** diameter, 0.26 / 0.31 / 0.36 mm minimum / typical / maximum. This section gives no approved PCB land or stencil dimensions. Tables 135 and 139 apply to different 0.80 mm pitch packages.
- [ST AN5967 Rev 7](https://www.st.com/resource/en/application_note/an5967-getting-started-with-hardware-development-for-stm32n6-mcus-stmicroelectronics.pdf), §4 p. 19 Table 8, maps Z0 to VFBGA142 and discusses laser microvias for dense packages. Sections 14.1 and 14.3, Figs. 23–24 pp. 38–39, show an example six-layer construction with L2 ground and recommend opposite-side BGA bypass capacitors. A signal escape on L2 departs from that example. Document an adjacent continuous return for the clock and all affected top traces, verify return continuity at the transitions and revisit local bypass placement before acceptance. ST gives no qualified laser process for this board here.
- [ST AN2639 Rev 10](https://www.st.com/resource/en/application_note/an2639-soldering-recommendations-and-package-information-for-leadfree-ecopack-mcus-and-mpus-stmicroelectronics.pdf), §4.4.4 p. 10, covers BGA reflow and actual assembly profiling. Confirm stencil release, registration and reflow on the intended process.

## Existing 40 mm study

KiCad 10.0.8 loads the native project library and board with matching 142 circular front lands and the correct marked corner. Each land, mask opening and paste aperture has nominal diameter 0.250 mm at zero expansion. This leaves 0.250 mm nominal solder-mask web and **zero radial mask registration allowance**. Registration error can therefore encroach on the copper. These inherited draft dimensions require package-specific review, including the solder-mask and stencil process. No approval follows from fitting the grid.

For a 0.120 mm P13–N12 diagonal trace between the 0.250 mm lands at P12 and N13, nominal copper separation to either neighbour is 0.500/√2 − 0.250/2 − 0.120/2 = **0.16855 mm**. The 0.160 mm local clearance rule leaves **0.00855 mm (8.55 µm)** geometric headroom. At that clearance the maximum circular land diameter in the corridor is approximately **0.26711 mm**. Recompute if width, position or actual lands change. The margin is a CAD measurement and excludes etch, mask, registration and process variation.

The proposed 0.300 mm capture lands over 0.100 mm holes give a nominal 0.100 mm radial annulus. At the empty N12 site the nearest BGA copper gap is 0.22500 mm. At the midpoint of vacant L3 and M3 it is 0.28402 mm. Neither local escape needs a hole through a BGA land. The script reports front laser vias within 1 mm of a ball, including the nearby enable return via if present. This local screen excludes other components, via-to-via details, coatings, actual drill taper, plating, laminate thickness, impedance, return planes and reliability. Require confirmation of stack-up, via registration, tent or fill, surface finish and assembly before a release. No component mass, energy or thermal measurements were obtained.

## Reproduce

Use KiCad 10 Python bindings. Set REVIEW to this folder, PROJECT to the recovered source root and HDI_BOARD to the proposed KiCad board. The first command checks the existing clock parent. The second inspects the supplied candidate.

```sh
/usr/bin/python3 -B "$REVIEW/check_land.py" "$PROJECT" --local-microvias 0
/usr/bin/python3 -B "$REVIEW/check_land.py" "$PROJECT" --board "$HDI_BOARD" --local-microvias 3
/usr/bin/python3 -B "$REVIEW/test_land_hdi.py" "$PROJECT"
```

Nine in-memory faults exercise changed processor identity, ball allocation, assigned clock, coordinate, NC land, copper, mask, paste and accidental via-in-pad. Full native DRC, complete pin parity and independent release review remain separate.
