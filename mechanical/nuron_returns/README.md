# the1DarkJ Nuron AIO Whoop • Return path study

Issue 17, Rev B0. Engineering source only. No fabrication, purchase, energising or installation.

Run from this directory with KiCad 10.0.8 and its Python bindings. This change requires the external 548-site study. Set STUDY to a clean trusted extraction of Study-548 with PCB SHA-256 `e865c1721ad95750be19c144dffecf9cd8e6263c6209e90de5b45435c2a5fec3` and native copper017/nuron-{erc,drc}.json reports. Set NEW to a new path outside it. Keep STUDY and NEW private and outside every source checkout. The generator copies other input files into NEW. Do not commit or publish either directory. Both steps are required. The second checks the output hash, unchanged rules, findings, preserved copper and connectivity.

```bash
/usr/bin/python3 -B return_path.py "$STUDY" "$NEW"
/usr/bin/python3 -B verify.py "$STUDY" "$NEW"
```

The 48 mm board remains an isolated trial. Four B-side moves preserve padded envelopes and original copper. U610 moves 1.2 mm towards the edge. Existing power-good and supply traces get extensions to the new land centres. R610 moves next to R611, bringing the feedback path away from the inductor side. C611 and R7421 rotate and move to open a path to the input. Do not infer switching performance from the result.

All U101 grounds meet through the exposed pad. The new through-via is outside the pad with a minimum via-to-pad copper gap of 0.2075 mm. This leaves little process margin against the 0.20 mm rule. A rejected same-net via at R306.2 forms a negative test for a condition that native DRC permits. Existing 0.20 mm routing and 0.55/0.30 mm through-via geometry are retained. The new 0.25 mm fanouts match regulator pin width and the short 0.60 mm local VBAT link fits the input lands. These are geometric trial widths without ampacity or thermal qualification.

[TI TPS63802, SLVSEU9D, tables 7-1 and section 12, p. 28](https://www.ti.com/lit/ds/symlink/tps63802.pdf) calls for short capacitor loops, close control and power ground joining, and separation of feedback and switching nodes. The local input cluster and feedback now have connectivity. Ground impedance at C610, AGND noise and feedback pickup require review. The C612 return is connected. Moving U610 increased the separation from both output capacitors. The direct XY distance from the centre of VOUT (U610.6) to C612.1 increased from 24.88 to 25.77 mm and to C613.1 from 18.60 to 19.75 mm. These distances exclude copper path length and layer changes. Y301 sits opposite the regulator. Repack this cluster before routing switching paths.

**Keep the board unpowered.** U610 EN and VIN share a local VBAT island with C610.1 and C611.1. There is no separate software inhibit. Battery distribution, both L610 switch nets, the C613 return and the R612 pull-up supply remain open. The existing FC_PG_N pair at U610.5 and R612.2 remains disconnected from U3103.6. Do not infer supply stability, current capacity, video independence, EMI performance, mass or endurance.

The output retains the same seven clearance errors, 16 schematic errors and all ignored checks. The inspection compares the input and output rule files, native reports and pad connectivity. A successful replay means the blocked study reproduced.
