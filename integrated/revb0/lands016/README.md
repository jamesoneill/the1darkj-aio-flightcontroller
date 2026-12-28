# B0 land patterns for 37 previously unresolved sites

**Issue 16 · fabrication blocked.** This work builds on the [gyro routing draft](https://github.com/jamesoneill/the1darkj-aio-flightcontroller/pull/65). The layout, power, flight, RF, ESC and validation workstreams share this B0-only assignment change. The archived sheets, original vendor files, upstream RF hardware, physical board and project copper rules are unchanged.

These measurements cover the land revision before [the GNSS correction](../gnss067/). With the two new links, 496 of 503 fitted entries now have local files.

The [assignment list](sites.csv) covers 35 fitted and two DNP sites. The [assembly overlay](assign.py) checks reference, value, MPN, original footprint and population before replacing only the footprint field. All 463 native nets and 1,695 endpoints retain their names, functions and types. No part ratings, production MPNs or assembly approvals follow from the new library entries.

| Check | Before | After |
|---|---:|---:|
| Fitted references backed by local files / 501 | 459 | 494 |
| Assigned fitted references missing a file | 41 | 6 |
| Fitted references without an assignment | 1 | 1 |
| Native ERC errors / warnings | 10 / 41 | 10 / 17 |
| Native cumulative layout errors / warnings under ordinary rules | 0 / 0 | 0 / 0 |
| Cumulative open connections / parity findings | 346 / 203 | 346 / 203 |

The previous inventory classified nine absent files as draft geometry because the footprint name contained DRAFT. The corrected check requires a real local file. [Qualification](../../../manufacturing/qualification016/) still counts zero qualified sites. It also flags differences between project aliases and the original subsystem tables. **None of the 37 newly resolved references is placed on the board.** Mass, energy use and whole-aircraft fit remain unverified.

## Native land check

[screen.py](screen.py) loads all 37 modules using KiCad 10.0.8, matches 307 distinct device terminals to the native XML and runs the unchanged child board rules in a temporary, widely spaced grid. The grid is solely a diagnostic fixture. Its 131 open connections have no bearing on the number of airwires on the 40 mm board.

The first check with generic DRL and DCU footprints reported 14 clearance errors and three reference or legend warnings. Ten clearance errors came from the two generic TI patterns with a 0.150 mm gap. The manufacturer examples below use a different width and column spacing. L610's 0.70 mm reference moved to the assembly layer. The final check has **four copper errors, all on U1004**, and no other ordinary violations. Each RF signal pad is 0.175 mm from each ground pad against a 0.200 mm minimum. No clearance exception was introduced. Review the manufacturer geometry with the fabricator and the RF designer before attempting the RF escape.

## Power, flight and video

- U610 and U670 use the same [DLA land as U1601](../primary011/the1darkj-B0-Primary011.pretty/TI_DLA0010A_DRAFT.kicad_mod). [TI TPS63802, Table 7-1 and drawing 4223750/D](https://www.ti.com/lit/ds/symlink/tps63802.pdf#page=36) specifies split paste on the long ground pad. The three pin maps agree. U610.6 still lacks a physical path to the flight loads. U670 PG pulls up to VBAT. Check levels before connecting test equipment.
- [Coilcraft XFL4015](https://www.coilcraft.com/getmedia/84927b8b-f089-421b-a7f4-a0fa23afe908/xfl4015.pdf#page=2) and [XEL4030](https://www.coilcraft.com/getmedia/8245f050-f190-4295-8c41-7c03d662ee3d/xel4030.pdf#page=3) both show 0.98 × 3.40 mm lands on 2.37 mm centres. L610 preserves the original XFL drawing with the short lead on pad 1. Both ends switch. L620's short lead is pad 2 on VIDEO_SW. Verify the 3.10 mm mounted height limit for the -102 part, tape suffixes, saturation, heating and orientation. The legacy base codes remain in the BOM.
- [U620 DRL0006A, TI 4223266/F](https://www.ti.com/lit/ds/symlink/tps61023.pdf#page=26) uses 0.67 × 0.30 mm on 1.48 mm centres. [U1401 DCU0008A, TI 4225266/A](https://www.ti.com/lit/ds/symlink/txu0202.pdf#page=33) uses 0.85 × 0.30 mm on 3.10 mm centres. Each has 0.50 mm pitch, 0.05 mm corner radii and a project choice of 0.04 mm mask expansion. The resulting 0.200 mm nominal copper gap leaves no tolerance margin.
- J901 preserves the three [A5 camera pads](../../../rev-a5-source/mechanical/WhoopAIO.pretty/Camera_3_Pads_DRAFT.kicad_mod) with a 0.25 mm courtyard allowance. The B0 variant follows the native engineering inventory and excludes the bare pads from placement. Check wire current, access, strain relief and procurement classification.
- [ESC land and neutral-voltage review](ESC.md) covers all 84 controller pins, the 0.080 mm nominal mask web and the unresolved divider problem. Keep the motors unpowered.

## RF and navigation

- [U1004, Johanson](https://www.johansontechnology.com/docs/4909/IPD-2450FM07D0034001T.pdf#page=3) uses the marked input toward the SX1281. The four numbered pads agree with the legacy [2450FM07D0034 drawing](https://www.johansontechnology.com/datasheets/2450FM07D0034/2450FM07D0034.pdf#page=2). Resolve the spacing error above, ground via pattern, controlled output and exact order suffix. The chip-side interface has its own impedance match.
- [U1006, Skyworks Figure 6](https://www.skyworksinc.com/-/media/SkyWorks/Documents/Products/1801-1900/SE2431L_202410L.pdf#page=11) uses a 4 × 3 mm top view with pin 1 at lower left. The ground paddle is 2.70 × 1.70 mm. Its 2.50 × 1.50 mm mask opening and four 1.03 × 0.53 mm paste windows give about 58.2% aperture area relative to the opening. Confirm the drawing's nominal 57% coverage target. Board layout must still join pins 9–12, 14, 18 and 25 and resolve the fifteen 0.254 mm filled and plated-over vias against the 0.30 mm through-drill rule. Verify orientation before using prior coordinates.
- J1101 uses a separate ground number for each of the two shell pads on the [Hirose U.FL candidate](https://www.hirose.com/product/p/CL0331-0472-2-01). Keep both on GND. Check the assembly stencil, cable direction and plug clearance. Compared with AnyLeaf, the stock J1001/J1008 local origins differ by 0.475 mm. Recheck rounded land corners on those and Y1001/Y1002. Keep upstream placement separate.
- [U1101, u-blox](MIA-M10Q.md) has 53 matching terminals. **D2 and E2 must connect to one another. F9 and G7 require grounding.** The original netlist left them open. The [B0 correction](../gnss067/) adds those paths. Hardware variant confirmation, placement and routing remain open. No footprint shorts have been used to hide these omissions.

## Seven fitted sites still lack files

| Sites | Dependency |
|---|---|
| FB1301, FB1302 | Select beads for the PMU and analogue rails after reviewing noise, impedance, DC bias and drop. |
| L1301 | [ST application guidance](https://www.st.com/resource/en/application_note/an5967-getting-started-with-hardware-development-for-stm32n6-mcus-stmicroelectronics.pdf#page=14) names a candidate. The [older drawing](https://www.farnell.com/datasheets/2021975.pdf) and [reference-only drawing](https://www.y-ic.es/datasheet/e3/DFE201612P-1R0M-P2.pdf#page=6) disagree on the Murata DFE201612P lands. Resolve the approval drawing and snubber. |
| J1201 | The three-pad USB name conflicts with four pins including an open VBUS detection terminal. Resolve the interface before changing the pad count. |
| J1202, J902 | Five SWD contacts and four VTX contacts need a mechanical mating or lead specification. The archived six-pad drawing has no confirmed mapping. |
| Y301 | No footprint assigned. The [crystal candidate](https://www.farnell.com/datasheets/2608076.pdf) places the two signals on pins 1 and 3, while the existing symbol uses 1 and 2. A circuit change and [clock qualification](../../../manufacturing/qualification016/README.md) are required. |

## Reproduction

Run from the repository root in a disposable checkout with history, the pinned RF submodule, KiCad 10.0.8 and stock library tables. Keep reports outside the tree. ERC and the grid DRC both return 5. The paired board comparison checks the failure reports and exits successfully when their expected relationship holds.

```sh
e=$(mktemp -d)
python3 -B hardware/assemble_rev_b0.py
python3 -B hardware/routing017/route_controls.py --check
kicad-cli sch export netlist --format kicadxml -o "$e/native.xml" hardware/rev-b0/the1darkj-whoop-aio.kicad_sch
python3 -B manufacturing/qualification016/audit.py "$e/native.xml" "$e"
kicad-cli sch erc --severity-all --exit-code-violations --format json -o "$e/erc.json" hardware/rev-b0/the1darkj-whoop-aio.kicad_sch
/usr/bin/python3 -B integrated/revb0/lands016/screen.py "$e/native.xml" "$e/isolated.json"
python3 -B hardware/routing017/compare_drc.py "$e/paired"
/usr/bin/python3 -B hardware/routing017/audit.py "$e/native.xml" --require-gyro-clear
/usr/bin/python3 -B hardware/routing017/check_legend.py
python3 -B -m unittest discover -s validation -v
python3 -B scripts/release_gate.py --phase integration
python3 -B scripts/pre_fab_gate.py --report "$e/pre-fab.json"
python3 -B scripts/release_gate.py --phase production
```

204 tests passed. The combined host regression passed with leak detection disabled locally because LeakSanitizer cannot run under ptrace. CI policy is unchanged. The integration check passed. The pre-fabrication check reported ten blockers. The production gate refused release with exit 2.

The eleven unmodified KiCad library files under Nuron_KiCad016.pretty and the modified separate-ground U.FL file are © KiCad Library contributors, [CC BY-SA 4.0 with library exception](LICENSE-kicad.md). The J1101 variant changes the library name, value and one shell pad number. [Original source names and SHA-256 checksums](stock.json) identify the copies in the KiCad 10.0.8 environment.
