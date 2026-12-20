# Local control routing for the 40 × 40 mm study

Open the [cumulative PCB](../rev-b0/DRAFT-control-routing-NOT-FOR-FABRICATION.kicad_pcb) and [matching KiCad project](../rev-b0/DRAFT-control-routing-NOT-FOR-FABRICATION.kicad_pro). The layout inherits the six-layer HDI study, four L1–L2 laser vias and its original scoped rules. [The control traces](control-paths.csv) connect 19 local schematic nets with 25 connections at 0.20 mm width. AI_MAIN_EN remains open to preserve space for the U1601 output capacitor and converter current loops. Missing active sequencer drivers still prevent the control circuits from operating. [Native power-path review](../../integrated/revb0/rails015/README.md)

The [regulator traces](u1701-paths.csv) add six local connections. C1701 and C1702 each have a 1.987 mm supply lead. Each capacitor has a dedicated 0.35 mm wide return to U1701 pin 2. The input and output return lengths are 5.567 and 5.996 mm. The 0.20 mm traces connect the EN pull-down. Pin 4 stays isolated. The supply and ground islands still need their board-wide connections. The closest front courtyard gap in this cluster is 0.260 mm to C601. The nearest 3 mm mounting keepout has 0.355 mm clearance in the XY projection. Frame height, loop impedance and capacitor response require separate verification. [TI LP5907 and electrical limits](../../integrated/revb0/aon013/REVIEW016.md)

R1701 retains its visible top-side designator. Its two 0.12 mm body strokes are on the fabrication drawing. The original strokes came within 0.100 mm of the resistor lands, below JLCPCB’s 0.150 mm pad-to-silkscreen requirement. KiCad reports the board-specific artwork as one library-footprint mismatch at R1701. [JLCPCB silkscreen capabilities](https://jlcpcb.com/capabilities/pcb-capabilities)

KiCad 10.0.8 reports **373 open connections**, down from 404 on the replacement-regulator HDI parent. It reports zero ordinary copper errors, 711 warnings and 217 schematic-parity findings. The earlier ST board had 405 opens. Replacing its second ground with the TI device's NC accounts for one fewer open. The remaining 31 were closed with copper. The study includes 162 of 533 electrical sites. Eight fitted parts have no assigned footprint and another 56 have no matching footprint geometry in the checkout. P1-001 remains on hold.

Reproduce from the checkout with KiCad 10.0.8, its Python bindings and a new temporary evidence directory.

```bash
evidence=$(mktemp -d)
python3 -B hardware/routing017/route_controls.py --check
kicad-cli sch export netlist --format kicadxml -o "$evidence/native.xml" hardware/rev-b0/the1darkj-whoop-aio.kicad_sch
/usr/bin/python3 -B hardware/routing017/audit.py "$evidence/native.xml"
python3 -B hardware/routing017/compare_drc.py "$evidence/paired-drc"
```

The copper audit compares the endpoints with the native schematic, the physical connections with the plan and the connected pads on other nets with the parent. The DRC uses the root schematic and archives reports for the HDI parent, the repositioned regulator before routing, and the routed study. No new reported local silkscreen overlaps or exposed-pad conflicts involve the regulator cluster. Assembly, RF, high-current motor paths, ground planes, thermal paths and complete component placement remain open. Mass and energy per flight remain unmeasured.
