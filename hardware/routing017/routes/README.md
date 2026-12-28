# Nuron B0.3 · 40 × 40 mm routing trial

**Do not fabricate or energise.** All 535 original on-board references fit in 523 electrical footprints. This study connects the [20 selected signal nets](PILOT.md), including the four motor commands on both sides of their series resistors. The power paths are incomplete. There is no demonstrated flight, motor, video, RF or AI operation.

![Actual saved copper on six layers. H1 is forward. All layers use the same top view.](routing.png)

This #17 trial stacks on [#70](https://github.com/jamesoneill/the1darkj-aio-flightcontroller/pull/70). The [package assumptions](../mini/) carry over, including 24 switches in 12 pairs, 24 do-not-populate sites and 16 passive changes still lacking candidate review. No signal was removed. The [new placement](LIMITS.md) brings all four converter inductors onto the same sides as their regulators. It costs longer motor 2 gate paths and leaves two front mounting margins below 0.15 mm at H1/U303 and H3/R2103. Check the frame, tools and antenna access. The parent CAD, inventory and acceptance gates are unchanged.

## Measured on saved KiCad 10.0.8 boards

| Check | Placement only | With routing |
| --- | ---: | ---: |
| Front / rear electrical footprints | 249 / 274 | 249 / 274 |
| Original on-board pins / physical numbered lands | 1,687 / 1,714 | 1,687 / 1,714 |
| Track segments / vias | 255 / 4 | 2,033 / 538 |
| Native open connections | 1,175 | 571 |
| Incomplete nets | 271 | 219 |
| Connected multi-land nets out of 297 | 26 | 78 |
| GND lands in largest group out of 425 | 7 | 393 |
| Clearance errors / schematic parity differences | 4 / 0 | 4 / 0 |
| Schematic errors / warnings | 10 / 11 | 10 / 11 |

The [per-net report](result.json) counts connected groups minus one for each net. This agrees with the full KiCad connectivity count before and after a native zone refill. The CLI lists only 499 unconnected items in each JSON report. A reduction of 604 opens does not predict routing effort. Ground accounts for 369 of those joins. All 255 original segments and four vias remain in place. The three new GND zones on In1, In2 and In4 have openings for mounts and the gyro. Signals split some reference copper. The audit finds no foreign gyro intrusion, missing bypass, orphan copper group or changed pad assignment. Minimum new via edge clearance to the checked mask and pads is 0.0992 mm against the 0.090 mm study limit.

## Specific blockers

1. **Processor escape.** [Six U1301 balls](ESCAPE.md) cannot escape with the ordinary 0.20 mm track and clearance rules and off-pad vias. The 0.5 mm ball grid constrains the first step. Evaluate a qualified filled and capped via-in-pad process or a different package and demonstrate escape on every affected net before committing the layout. Keep the existing CAM_PCLK exception local.
2. **RF.** [U1004 and the antenna paths](RF.md) need a compatible land pattern and verified matching. All four clearance errors are within the filter footprint. The gaps are 0.175 mm against 0.200 mm. The GNSS straps and six receiver ground ties are present. Neither feed is complete. U1006 thermal spreading still needs manufacturer review.
3. **Power and returns.** J601.1 has eight local microvia ties into ground. Battery positive and all 66 VBAT joins remain open. Another 32 ground lands are isolated. The U610 switch pair and one U670 switch leg are still open. Re-place the motor 2 control and bridge components, complete the motor current paths, then validate bypass loops, impedance, current capacity and heat rise. The widths illustrate connectivity only.
4. **Missing control logic.** The [ERC review](ERC.md) identifies eight AI control nets without active drivers. The separate sequencer study is outside these 523 sites. The original netlist fits. A complete implementation of its missing functions may require more area. Prove power sequencing, AI-off isolation, independent pilot video, control and failsafe before any bench release.
5. **Assembly and review.** The [six-layer HDI process study](../../../integrated/revb0/hdi016/PROCESS.md) requires fabricator confirmation. This trial adds 453 single-stage microvias (0.30/0.10 mm) and 81 through vias (0.50/0.30 mm). Check registration, mask, drill tolerances, panel, yield, returns and timing. Mass and energy per flight are unmeasured. Independent review and all four units remain on hold.

## Reproduce from the repository root

Use the KiCad 10.0.8 CLI, matching Python pcbnew bindings, and KiCad libraries as in the [placement instructions](../mini/). The tool creates two editable review projects outside the checkout. Keep each project's rules, tables and sheets together. Open the .kicad_pro in the routed directory.

```sh
set -eu
work=$(mktemp -d)
src=hardware/routing017/routes
kicad-cli sch export netlist --format kicadxml -o "$work/base.xml" hardware/rev-b0/the1darkj-whoop-aio.kicad_sch
status=0
/usr/bin/python3 -B "$src/study.py" "$work/base.xml" "$work/build" || status=$?
test "$status" = 5
cmp "$src/result.json" "$work/build/audit.json"
test -s "$work/build/escape.json"
```

Exit 5 is the native unresolved DRC result. Unexpected errors and changed review invariants fail separately. See placement.json, audit.json and escape.json under the build directory and the native ERC/DRC reports under routed. To check a separately saved board, run [audit.py](audit.py) with the placement PCB and routed PCB as arguments and [escape.py](escape.py) with the routed PCB.

[plan.txt](plan.txt) uses the [placement format](../mini/). [copper.txt](copper.txt) stores the selected tracks and vias after placement and path searches. It replays the exact geometry without running a router. Each row uses micrometres from board origin (100, 100) mm and layer index 0 to 5 from front to rear. A final label records the routing group. Rows are either `T net layer x1 y1 x2 y2 width group` or `V net first last x y diameter drill group`. [gnss067.py](gnss067.py) and [front_end.py](front_end.py) generate and recheck the local GNSS and ground bridges. [study.py](study.py) creates and refills the three zones. KiCad assigns fresh UUIDs on generation. Compare measurements and physical connections across runs.
