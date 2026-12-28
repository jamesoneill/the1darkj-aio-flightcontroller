# Local control routing for the 40 × 40 mm study

**[Board-wide capacity check](capacity/)** shows that 454 known components alone exceed the current two-face rectangular placement budget by at least 93.03 mm². Repositioning those parts alone cannot close the gap.

Open the [cumulative PCB](../rev-b0/control-routing/DRAFT-control-routing-NOT-FOR-FABRICATION.kicad_pcb) and [matching KiCad project](../rev-b0/control-routing/DRAFT-control-routing-NOT-FOR-FABRICATION.kicad_pro). The layout inherits the six-layer HDI study, four L1–L2 laser vias and its original scoped rules. [The control traces](control-paths.csv) connect 19 local control nets with 25 connections and add four ground ties, all at 0.20 mm width. AI_MAIN_EN remains open to preserve space for the U1601 output capacitor and converter current loops. Missing active sequencer drivers still prevent the control circuits from operating. [Native power-path review](../../integrated/revb0/rails015/README.md)

U2001 on the front and U2601 on the rear each have a 2.20 mm trace from device ground (pin 2) to the unused open-drain status output (pin 5), plus 0.65 mm of copper to the adjacent unused pin 4. These four traces use the pad face and need no vias. TI requires grounding the unused status output and allows pin 4 to be grounded. These are local ground islands. Connection to the board return and the VIN/VOUT current paths remains open. Raw ERC retains both ST/GND diagnostics. [TI LM66100 pin functions, p. 3](https://www.ti.com/lit/ds/symlink/lm66100.pdf#page=3)

The [regulator traces](u1701-paths.csv) add six local connections. C1701 and C1702 each have a 1.987 mm supply lead. Each capacitor has a dedicated 0.35 mm wide return to U1701 pin 2. The input and output return lengths are 5.567 and 5.996 mm. The 0.20 mm traces connect the EN pull-down. Pin 4 stays isolated. The supply and ground islands still need their board-wide connections. The closest front courtyard gap in this cluster is 0.260 mm to C601. The nearest 3 mm mounting keepout has 0.355 mm clearance in the XY projection. Frame height, loop impedance and capacitor response require separate verification. [TI LP5907 and electrical limits](../../integrated/revb0/aon013/REVIEW016.md)

The project uses five local footprint variants to meet the fabricator’s 0.150 mm legend-to-pad limit. R1701 and the other 81 nonpolar 0402 parts have their two body strokes on the assembly drawing. Crowded designators appear on the assembly layers. R1701 and C1702 retain visible top references. Both test points retain printed identification rings. Q2801, Q2802 and U1501 retain pin-one marks in the pin-one corner. The R1803 reference is mirrored at (103.5, 120.35) on the back, with 1.0 mm character height and 0.15 mm strokes. It clears TP1501 and R1502. The native screen checks every footprint graphic against its own numbered pads. It also checks these five rings and pin-one marks and the R1803 reference against surrounding pads, mask openings and displayed ink on the same side. Check process-specific mask expansion before accepting the legend. [JLCPCB legend capabilities](https://jlcpcb.com/capabilities/pcb-capabilities)

## Gyro placement and bypass

**P1-001 remains on hold.** This is a partial electrical study. The [original board](https://github.com/jamesoneill/the1darkj-aio-flightcontroller/blob/799d5009ec444fe2f5e7eec90215554fade3b19b/hardware/rev-b0/control-routing/DRAFT-control-routing-NOT-FOR-FABRICATION.kicad_pcb) placed the ICM-42688-P above the TPS62823. The revised front-side U102 centre is (120.85, 112.30) mm with A1 unchanged. Rear U320 is at (120.00, 116.55) mm. The nominal bodies now have a 2.00 mm gap. The [six-layer check](gyro_projection.py) detects the original nine foreign pads and 1.5625 mm² package overlap on the old board. Both counts drop to zero on this candidate, including the switch track. The shortest distance from the sensor body to an M2 pad courtyard is 14.055 mm. The M2 bridge and phase copper remain absent.

[Issue 63](https://github.com/jamesoneill/the1darkj-aio-flightcontroller/issues/63) and [issue 17](https://github.com/jamesoneill/the1darkj-aio-flightcontroller/issues/17) cover these changes. The flight, layout and validation work uses the same schematic, inventory and child board. The parent studies retain their original component poses.

| Bypass | Local supply | Supply path | Ground path to U102.6 |
|---|---|---:|---:|
| C201, 100 nF | U102.8 VDD | 1.188 mm | 3.836 mm |
| C202, 2.2 µF | U102.8 VDD | 2.922 mm | 5.322 mm |
| C203, 10 nF | U102.5 VDDIO | 1.362 mm | 1.238 mm |

These are routed centreline distances through the [front traces](gyro-paths.csv). The three pad pairs use [candidate manufacturer reflow lands and part numbers](../../integrated/revb0/flightland016/README.md). Confirm minimum effective capacitance at bias, stencil release and tolerance. U102.5 and .8 reach U101.1 and .48. The flight regulator U610.6 reaches them in the schematic alone. The local sensor ground island still needs a low-impedance board return. Pins 2–3 and 9–11 have separate local ties pending that return. All new fanouts leave the gyro directly outward. Recheck with planes, vias, clock, SPI, motor and regulator routes present. [TDK DS-000347 §§4.1–4.3](https://product.tdk.com/system/files/dam/doc/product/sensor/mortion-inertial/imu/data_sheet/ds-000347-icm-42688-p-v1.6.pdf#page=20) · [TDK AN-000393](https://invensense.tdk.com/wp-content/uploads/documentation/AN-000393_TDK-InvenSense-IMU-PCB-Design-and-MEMS-Assembly-Guidelines.pdf#page=6)

The [rear traces](buck-paths.csv) connect U320.6 directly to L320.1 over 1.625 mm. The C320 input path is 2.698 mm and its PGND path is 3.624 mm. The L320 output reaches C321 and C322. The divider and feed-forward capacitor sense at C322.1. R321.2 has a dedicated lead to AGND, which joins PGND locally. Feedback from U320.2 to R321.1 is 3.286 mm. The 0.20 mm ground neck between the rows and 0.30 mm switch trace need impedance, thermal and current review. Some adjacent routes are at the 0.20 mm clearance limit. U320 has no bulk feed, power-good pull-up supply or active enable driver. The pull-down alone cannot establish safe sequencing. [TI TPS62823 §§11–13](https://www.ti.com/lit/ds/symlink/tps62823.pdf#page=21)

The [18 moved sites](gyro_cluster.py) include five provisional BGA capacitors and the battery monitor's R2101 and C2101. Revisit their pin distances, M4 proximity and feedback routing. The minimum changed courtyard gap is 0.160 mm and R2101 clears the H3 mounting square by 0.325 mm. C202.1 projects over part of the rear Q2801 discharge pad outside the gyro footprint. The flight supply also crosses the area above the enable network. Check coupling, loop inductance, strain and converter heating with the final stack. The board carries the same schematic population. Mass, endurance and thermal effects remain unmeasured.

## Native results and remaining work

**Current inventory after [the GNSS change](../../integrated/revb0/gnss067/)** has 165 of 535 electrical sites placed and 164 of 503 fitted entries placed. Of 370 missing sites, 339 are fitted. The two extra links have no copper yet. The native board counts for opens, parity and ordinary rules remain unchanged.

The following comparison records the earlier routing and footprint revisions, before the GNSS schematic update.

| KiCad 10.0.8 check | Previous cumulative board | Revised cumulative board |
|---|---:|---:|
| Placed electrical sites / 533 | 162 | 165 |
| Placed fitted entries / 501 | 161 | 164 |
| Open connections | 370 | 346 |
| Ordinary rule errors / warnings | 0 / 649 | 0 / 0 |
| Reported schematic parity findings | 217 | 203 |
| Schematic ERC errors / warnings | 10 / 41 | 10 / 17 |

The original gyro review below records 41 ERC warnings. The subsequent footprint assignments reduced this to 17 without changing the board. The full native ERC and DRC both return **5**. The candidate has 255 track segments and four vias. All 175 previous copper objects remain, with 84 new segments. Adding six lands and making 30 local connections reduces opens by 24. The cumulative comparison to the HDI parent is 405 opens plus six new lands minus 65 connections on 29 nets. The separate studies must not be added together.

KiCad lists the first 199 missing footprints and four mechanical extras, H1–H4. Adding C201–C203 exposes R7123–R7125 in the capped list. The earlier inventory comparison found 368 absent board references, 337 of them fitted, including 140 fitted ESC sites. The [follow-up library review](../../integrated/revb0/lands016/) resolved 35 fitted sites and two DNP sites. Six fitted references still lack geometry and Y301 lacks a footprint assignment. The 12 motor pads and TP1501/TP1601 now follow their symbols' engineering inventory flags. They remain bare PCB features excluded from pick-and-place.

Both FRONT arrows point to H1. Confirm actual gyro, camera and optical axes before accepting firmware orientation. Mirrored rear artwork and assembly designators keep the legend off exposed pads. The [rear conversion](rear.py) expresses the old X reflection using KiCad's Y reflection and a half turn. Native checks compare physical coordinates of 260 pads, 337 graphics and 491 text items on 77 rear footprints. The four mounting holes recover the stock 3.25 mm courtyard, drawing and reference with unchanged 3 mm NPTH drills. The gyro revision resolved 31 footprint aliases, including a local unmodified [KiCad mounting hole](../rev-b0/control-routing/footprints/MountingHole.pretty/MountingHole_3mm.kicad_mod) from the KiCad 10.0.8 environment. © KiCad Library contributors, [CC BY-SA 4.0 with library exception](../../rev-a5-source/sensors/vendor/LICENSE-kicad.md). Supplier mask growth still needs checking, particularly beside the U1701 pin-one dot.

Independent geometry review of board SHA-256 `00dea2fc4904c7316f1662116070df6b7ae6005dc72445751ffd798ec75c2dd8` confirmed clearance under U102 and local continuity. The native exports retained 463 nets and 1,695 terminals. [Independent measurements](review063/geometry.json) · [Native report summary](review063/native.json) · [Rear comparison](review063/rear.json) · [Seven rejected defects](review063/mutations.json)

Before P1-001, complete the authoritative PCB, remaining power sequencing, flight rail, returns, ESC, RF and signal routing, verified BOM, target firmware and independent release review. After a separate release decision, record gyro noise spectra and rail ripple with the AI supply off, starting and under load. Log temperature drift, mounting strain, vibration response, SPI errors and axis polarity against the flight reference. Keep propellers off for first-article bench work and hold P1-002 through P1-004. [First-article record](../../manufacturing/handoff/P1-001-first-article.md)

## Reproduce from the repository root

Use KiCad 10.0.8 with its stock library tables, Python bindings and a fresh evidence directory. The four DRC reports isolate the parent, moved AON cluster with original libraries, new placement and routed board. The comparison requires identical project rules and ignored checks, an exact match of placement and routed diagnostics, and unchanged open counts outside the planned nets.

```bash
evidence=$(mktemp -d)
python3 -B hardware/routing017/route_controls.py --check
kicad-cli sch export netlist --format kicadxml -o "$evidence/native.xml" hardware/rev-b0/the1darkj-whoop-aio.kicad_sch
kicad-cli sch erc --severity-all --format json -o "$evidence/erc.json" hardware/rev-b0/the1darkj-whoop-aio.kicad_sch
/usr/bin/python3 -B hardware/routing017/audit.py "$evidence/native.xml" --require-gyro-clear
/usr/bin/python3 -B hardware/routing017/check_legend.py
/usr/bin/python3 -B hardware/routing017/test_gyro_projection.py -v
python3 -B hardware/routing017/compare_drc.py "$evidence/paired-drc"
```
