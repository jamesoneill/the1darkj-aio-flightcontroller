# Nuron B0.3 · 40 × 40 mm miniaturisation trial

**All 535 on-board schematic references have a place on the two faces. Fabrication remains on hold.** Fitting the land patterns establishes a packaging option. The board needs further placement, routing, power, thermal, RF and assembly work before hardware review.

![Trial front and rear in the same top-view coordinate system. H1 is the nose. Copper routes omitted.](placement.png)

This isolated #17 study builds on #69 at a336c33ac33cb7710e7084b37b1e0b0030203e34. The [original capacity result](../capacity/) still applies to the old packages. The source schematic, inventory, BOM, parent PCB and fabrication gates are unchanged. The editable trial includes its own schematic, board, relative library tables, project and original rule file.

## What fits

- **523 electrical footprints** span 268 front and 255 rear sites. Each of the 12 motor phases uses one two-die package with two independent gates. All 24 switches, 24 DNP positions, probe targets and interface signals remain represented. IF1 is the original off-board host boundary. The four unnumbered mechanical mounting holes are PCB-only.
- A separate [terminal audit](validate.py) checks all 1,687 original on-board pin assignments against the saved PCB, including both drain paddles on every dual MOSFET. The 1,714 numbered copper lands include repeated pad numbers. The trial exports 462 nets and zero schematic parity findings.
- The six-layer outline, four drills, 12 phase pads, gyro cluster, battery connection and downward optics keep their original positions and orientations. The arrows point to H1. Every one of the 255 existing track segments and four vias is retained on its original net. The 65 track-connected parts stay fixed. The U2402 variant moves pin-one ink only.
- The [plan](plan.txt) uses the original 38 mm inner window, chamfer constraints and four 6 mm square reservations on each side. Minimum gap between study boxes is 0.1515 mm against 0.150 mm. The native front mounting circles extend beyond those squares. H1/U303 and H3/R2103 are closer than 0.150 mm to the circles without intersecting. Check real grommets, frame and tool access.

## How the space was recovered

| Change | Evidence | What remains open |
| --- | --- | --- |
| 332 passive land changes including 256 EIA 0201 sites | [Applied choices](applied.csv) and [land review](PASSIVES.md) | 16 changed sites lack a matching candidate review. Check bias, derating, pulse energy, RF response, converter stability and assembly yield. |
| 24 discrete transistors in 12 complementary packages | [Pin crosswalk](fets.csv) and [ratings](fets.md) | Lower voltage margins, hot losses, transient stress, reset state, neutral sensing and gate drive remain open. |
| 44 test, interface and previously unresolved positions | [Pad and component evidence](ACCESS.md) | The smaller service contacts assume probes. Confirm simultaneous fixture access, solderability, wire exits, current, crystal accuracy and component selections. |

We packed larger parts around the retained copper, moved and rotated remaining footprints on both faces and reassigned equivalent lands to shorten local connections. The saved coordinates are the replay input. The resulting spaced bounding rectangles cover 1,144.56 mm² on the front and 1,147.10 mm² on the rear. These totals include the extra 0.15 mm per axis on each electrical site. The remaining area is fragmented.

## Electrical hold

The [observed checks](observed.json) describe a held trial. Review [placement distances and fixture conflicts](LIMITS.md) before attempting routing.

1. Native KiCad connectivity counts **1,175 unrouted connections**. The DRC JSON lists only 499. Zero native courtyard, silk or library findings and a clear gyro projection cover the current geometry only.
2. All four ordinary DRC errors are on U1004. The [Johanson drawing, page 3](https://www.johansontechnology.com/docs/4909/IPD-2450FM07D0034001T.pdf#page=3) and [earlier drawing, page 2](https://www.johansontechnology.com/docs/895/2450FM07D0034_gX120Po.pdf#page=2) show why the footprint needs engineering review. A 0.65 mm opening with a 0.30 mm centre land gives 0.175 mm gaps. The board requires 0.200 mm. No rule was relaxed. Resolve the part or obtain a validated alternative land before routing.
3. ERC reports **10 errors and 11 warnings**. Eight power inputs remain undriven and two pin conflicts remain errors. The local library resolves six original footprint-link warnings. No electrical error has been waived.
4. Preserve pilot control, ELRS, camera and flight MCU operation when AI is disabled. Resolve #16, #17, #18 and #67 findings, qualify all changes, then repeat physical, electrical and independent release review. Total mass, energy per flight, switching margins, optical clearance and thermal performance remain unknown. P1-001 through P1-004 remain on hold.

## Reproduce from the repository root

Use KiCad 10.0.8, its matching pcbnew Python bindings and a fresh output directory. The output project is independent of the repository after generation. KiCad may assign fresh UUIDs to new objects.

```sh
set -eu
d=hardware/routing017/mini
out=$(mktemp -d)
kicad-cli sch export netlist --format kicadxml -o "$out/base.xml" hardware/rev-b0/the1darkj-whoop-aio.kicad_sch
rc=0
/usr/bin/python3 -B "$d/build.py" "$out/base.xml" "$out/study" || rc=$?
test "$rc" -eq 5
/usr/bin/python3 -B "$d/evidence.py" "$out/study" "$out/base.xml" > "$out/measured.json"
diff -u "$d/observed.json" "$out/measured.json"
```

Exit 5 records the expected native violations. An identical summary confirms reproduction of those blockers. Inspect both JSON reports in the output directory. No release, manufacturing or purchase outputs are generated.

Plan columns are reference, side (0 front, 1 rear), quarter-turn for movable parts, left, top, width and height. Coordinates and vertex spans are in µm in KiCad top-view coordinates. Fixed poses come from the parent board. The script checks every final face, box and origin against the plan and checks rule spacing after saving.
