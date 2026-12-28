# B0 passive placement candidates · #16 and #17

[Applied choices](applied.csv) record the actual 385 R and C sites used in this placement. An empty applied file keeps the baseline geometry. A candidate is an unqualified part for engineering review. Never use these records for procurement.

| Final choice | Sites | Fitted | Spaced area saved, mm² | Fitted saving, mm² |
|---|---:|---:|---:|---:|
| Initial trial | 208 | 189 | 269.25 | 244.56 |
| Conditional | 124 | 121 | 225.94 | 221.32 |
| Baseline | 53 | 53 | 0 | 0 |
| Changed sites | 332 | 310 | 495.19 | 465.87 |

The [initial screen](passives.csv) has 335 proposals and their original savings estimates. The [follow-up review](candidates.csv) examines the 49 gaps. The final pass restores C318, C319 and C1012 to baseline. C1318, C1319, C1322, C1323, C315, C903 and C325 use C0603 lands in place of the initial C0402 options. No application-hold part was adopted. Blocked examples in the review table remain for traceability.

Of 332 land changes, 286 have a named first-pass example, eight have additional individual drawing evidence and 22 have family-level evidence. The remaining 16 include the seven larger-case holds and C612, C613, C622, C623, C632, C7160, C7260, C7360 and C7460. Load values for the unchanged C318 and C319 remain unresolved.

Each saving compares the axis-aligned native courtyard vertex spans, using (width + 0.15) × (height + 0.15) in mm² for each old and proposed site. These values differ from a sum of polygon areas or an orientation-independent bound. The 22 non-fitted sites in the change set still need lands. All 38 references with tracks connected to their pads on the cumulative control board keep their geometry. Other unchanged sites include precision dividers, R501, R801, R2801/R2802, C2101 and the three reservoirs.

## Reflow lands

Dimensions in mm. Two rectangular pads lie at ±X on the horizontal axis with pad 1 on the left. The courtyard and body drawings are project choices. The solder mask and paste layers use the footprint defaults. All reference marks are on the assembly layer.

| File | Manufacturer case and evidence | X | Pad length × width | Gap | Outer span | Nominal courtyard |
|---|---|---:|---:|---:|---:|---:|
| R0201 | [Panasonic ERJ, 0603 metric](https://industrial.panasonic.com/cdbs/www-data/pdf/RDM0000/DMM0000COL17.pdf#page=1) | 0.275 | 0.25 × 0.30 | 0.30 | 0.80 | 1.00 × 0.55 |
| C0201 | [TDK C0603](https://product.tdk.com/en/search/capacitor/ceramic/mlcc/info?part_no=C0603X5R1A104K030BC) | 0.275 | 0.25 × 0.30 | 0.30 | 0.80 | 1.00 × 0.55 |
| C0402 | [TDK C1005](https://product.tdk.com/en/search/capacitor/ceramic/mlcc/info?part_no=C1005X7R1C104K050BC) | 0.40 | 0.40 × 0.50 | 0.40 | 1.20 | 1.40 × 0.75 |
| C0603 | [TDK C1608](https://product.tdk.com/en/search/capacitor/ceramic/mlcc/info?part_no=C1608X5R1A226M080AC) | 0.65 | 0.60 × 0.80 | 0.70 | 1.90 | 2.10 × 1.20 |
| C0805 | [TDK C2012 example, NRND](https://product.tdk.com/en/search/capacitor/ceramic/mlcc/info?part_no=C2012X5R1A226K125AB) | 0.85 | 0.75 × 1.15 | 0.95 | 2.45 | 2.65 × 1.65 |

The Panasonic example gives gap, outer span and width. [TDK's reflow drawing, p. 12](https://product.tdk.com/system/files/dam/doc/product/capacitor/ceramic/mlcc/specification/mlccspec_commercial_general_c1608x7r1a106_en.pdf#page=12) uses gap, single-land length and width. C0805 uses the geometry example only. Verify package tolerance, solder fillet, pick-and-place clearance, tombstoning, stencil release, mask registration and thermal balance with the assembler. Confirm the process can handle the 0.25 × 0.30 mm pads on both sides.

## Electrical checks before adoption

1. [Panasonic ERJ1GNF](https://industrial.panasonic.com/ww/products/pt/general-purpose-chip-resistors/models/ERJ1GNF1002C) offers 1% tolerance and 50 mW nominal. Check derating and TCR on every divider. The [ERJ1G jumper](https://industrial.panasonic.com/cdbs/www-data/pdf/RDA0000/AOA0000C301.pdf#page=2) is rated 0.5 A with up to 50 mΩ. Verify every zero-ohm path individually, particularly camera power and the four ESC VDD links. R1102 needs RF review. R1103/R1104 still require separate, fitted ground links. Check repetitive gate pulses, DShot edges and video termination power.
2. The [TDK 100 nF 0201 curve](https://product.tdk.com/en/system/files?file=dam%2Fdoc%2Fproduct%2Fcapacitor%2Fceramic%2Fmlcc%2Fcharasheet%2Fc0603x5r1a104k030bc.pdf) shows roughly 50% loss at 3.15 V. A [1 µF 0201 example](https://product.tdk.com/en/system/files/dam/doc/product/capacitor/ceramic/mlcc/charasheet/c0603x5r0j105m030bc.pdf) loses about 65% at the same bias. These are typical curves. Validate minimum effective capacitance, temperature class, aging, loop stability, ripple and shutdown energy. Retain the larger case wherever those checks fail. Explicit 100 nF X7R requirements keep a 0402 case.
3. Reserve room for short return paths and separate RF matching, crystal loading and high-current loops. Re-run actual placement and native clearance checks after resolving the conditional sites. Assembly mass, energy per flight, copper, electrical operation and assembly fit remain unverified.
