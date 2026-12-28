# B0.3 RF and GNSS · #17 / #67

**Fabrication hold.** This pass preserves the pilot radio and GNSS interfaces. Three local GNSS connections can be routed without altering either matched antenna path. They do not establish RF performance.

## U1101 straps

[UBX-22015849 R08, table 10 and notes 17–18](https://content.u-blox.com/sites/default/files/documents/MIA-M10Q_DataSheet_UBX-22015849.pdf#page=10) requires D2–E2 joined, F9 and G7 grounded. The schematic uses separate populated zero-ohm links for compatibility. Keep their module-side nets isolated. R1101 moves to the rear. R1103 and R1104 take the former R1104 and R1101 positions on the front.

| Connection | Trial route | Check |
| --- | --- | --- |
| D2 to E2 | 0.500 mm direct on front | No other terminals |
| F9 to R1103.1 | 0.977 mm on front | R1103.2 shares the main GND group |
| G7 to R1104.1 | 2.535 mm XY including 1.500 mm on In1.Cu | R1104.2 shares the main GND group |

All seven segments use 0.200 mm width. The G7 escape uses 0.300 mm laser microvias with 0.100 mm drills at vacant H7 (122.560, 109.120 mm) and outside the module (124.060, 109.120 mm). Minimum via-edge spacing to adjacent U1101 lands is 0.215 mm. Check drill registration, tenting and the dielectric aspect ratio. Confirm jumper qualification and the complete ground return before accepting the straps.

On the #70 board with the three resistors permuted, this isolated change reduced native connectivity from 1,175 to 1,172 opens. KiCad 10.0.8 reported zero parity differences and only the four original U1004 clearance errors. The local check rejected a removed segment on each net. The saved routing study also passes these three direct checks. Ground pads A9 and C9 are still isolated.

[UBX-21028173 R04, pp. 80–81](https://content.u-blox.com/sites/default/files/documents/MIA-M10Q_IntegrationManual_UBX-21028173.pdf#page=80) illustrates inner routing for non-RF signals and a solid reference for the RF feed. Preserve an uninterrupted ground reference at B9, R1102 and J1101. Verify 50 Ω against a selected stack, ground stitching, isolation from switch nodes, antenna location and TCXO heating.

## U1004 manufacturing conflict

[Johanson 36S00250 Rev 2.0, pp. 1–3](https://www.johansontechnology.com/docs/4909/IPD-2450FM07D0034001T.pdf#page=3) retains the [legacy drawing](https://www.johansontechnology.com/docs/895/2450FM07D0034_gX120Po.pdf#page=2). Its 0.650 mm signal-pad opening encloses a 0.300 mm-wide ground land above and below the centre. Even at perfect centring the largest shared gap is (0.650 − 0.300) / 2 = **0.175 mm**. Moving, rotating, changing routing layers or shifting the ground lands cannot meet 0.200 mm at all four gaps. The project minimum would need at least 0.700 mm opening at that land width. No altered land is proposed.

Pin 1, on the marked side, is matched to SX1281 RFIO. Only the pin 3 output is specified at 50 Ω. The drawing calls out 0.150 mm separation between the RFIC and filter pads on the **same net** and Ø0.200 mm through holes. Confirm the finished-hole process against the project's Ø0.300 mm minimum drill. Request dimensioned CAD, S-parameters and a compatible alternate geometry from [Johanson applications](https://www.johansontechnology.com/ask-a-question/). A generic two-port 50 Ω filter cannot be assumed equivalent. Keep the present pads and clearance rules until a verified change is available.

## U1006 ground and heat spreading

[Skyworks SE2431L 202410L, figure 6](https://www.skyworksinc.com/-/media/SkyWorks/Documents/Products/1801-1900/SE2431L_202410L.pdf#page=11) joins pins 9–12, 14 and 18 to exposed pad 25. Six local 0.200 × 0.600 mm traces join these seven pads on the component face. Their endpoints land inside the paddle on either face at all four orthogonal rotations. In an isolated run after the GNSS bridges, KiCad read back all seven pads on one island and counted 1,166 opens. Removing one bridge failed the direct-connection check. The two changes together left only the four original U1004 clearance errors and zero parity discrepancies.

The narrow straps provide continuity. Figure 6 also shows a solid copper extension at pins 9–12, a 15-hole pattern at Ø0.254 mm, at least 0.025 mm wall plating, conductive fill and plated caps. A literal Ø0.254 mm through-drill would fail the 0.300 mm minimum. The 0.520 mm centre spacing would also give only 0.220 mm between enlarged Ø0.300 mm drills against the 0.250 mm hole-to-hole minimum. Obtain a process-specific drawing that distinguishes finished diameter from tool size, then qualify the solid copper, thermal spreading, mask and stencil together. Do not infer a power rating or successful heat removal from continuity alone.
