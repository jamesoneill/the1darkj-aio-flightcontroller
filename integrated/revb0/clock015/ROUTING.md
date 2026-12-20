# Nuron Rev B0 camera clock routing study

Issue 15 • 13 December 2026 • partial placement and routing • do not fabricate

The 40 mm study retains 162 prior placements including four mechanical items. Four additional components use 11 front pads. There are 43 front copper segments, each 0.20 mm wide, and no vias or planes. The new local copper connects nine pad pairs in the connectivity graph. This changes 405 open connections on the placement study to 416 before routing and 407 after routing. Existing placement and routing density give no proof that the whole AIO fits.

## Native verification

Run from the review checkout root using KiCad 10.0.8 and its Python bindings. The two DRC invocations intentionally report violations and exit 5. Run each separately if the shell stops on nonzero status. Keep the project footprint table and its linked libraries in the checkout.

```sh
base=hardware/rev-b0/DRAFT-placement-study-NOT-FOR-FABRICATION.kicad_pcb
study=hardware/rev-b0/DRAFT-clock-route-NOT-FOR-FABRICATION.kicad_pcb
/usr/bin/python3 -B integrated/revb0/clock015/test_route_native.py "$base" "$study"
kicad-cli pcb drc --severity-all --exit-code-violations --format json -o /tmp/nuron-base.json "$base"
kicad-cli pcb drc --severity-all --exit-code-violations --format json -o /tmp/nuron-clock.json "$study"
```

By default the native test exports a fresh XML netlist alongside the temporary mutations. Alternatively supply a third positional argument pointing to a native XML export of this exact schematic. All 676 numbered pad occurrences must agree with their XML nodes. U504.1 has two lands. The 96 previously blank numbered pads must have distinct explicit singleton no-connects, and all 14 unnumbered features stay netless. Only U1301.M15 converts the literal XML pin-name slash in `JTDO/TRACESWO` to KiCad's `JTDO{slash}TRACESWO` board encoding. Of 166 footprints, 123 have MPN text, 28 have empty MPN fields and 15 lack that field. Field parity does not establish part availability.

The native audit enumerates each connected pad island and every participating segment. It checks old pad geometry, permits only sheet *path* case normalization for net names and rejects six deliberate track deletions on disposable copies. The separate DRC check found 57 clearance errors in each board, identical by error type, description, pad names and coordinates. Both reports contain 711 warnings. No violation in either report implicates a new segment or any of the four added references. Neither board passes DRC.

| Net | Connected island | F.Cu length | Remaining work |
|---|---|---:|---|
| DEC_SCLK | U303.9, U304.2 | 16.7906 mm | Verify waveform, loading and return path |
| CAM_CLK_DISABLE | R308.1, U304.1 | 7.0262 mm | U1301.K3 is isolated |
| CAM_PCLK | U304.4, R309.1 | 2.3884 mm | U1301.P13 is isolated |
| 3V3_AI_MAIN | U304.5, C313.1, R308.2, C1308.1 | 10.1334 mm | Local bypass island only, no regulator feed |
| GND | U304.3, C313.2, R309.2, U1301.R15 | 8.1632 mm | Local ground island only, no continuous reference |

The 5.375 mm parallel section of DEC_SCLK and the high-impedance OE pull-up has 0.43 mm centre separation. Validate coupling, supply transients, power-off conditions and reset strap timing with extracted geometry and later bench measurements. The local R309 tie and R308 pull-up cannot control the disconnected processor balls. No camera sampling, boot or isolation claim follows from these traces.

## Why the last two connections stop

The geometry below is specific to the current draft U1301 land pattern and KiCad settings. Dimensions are in millimetres. The default clearance is 0.200, minimum track width 0.200, minimum through-via diameter 0.500 and neighbouring pad radius 0.125. A track centre must stay at least 0.425 from each obstructing pad centre. A through-via centre must stay at least 0.575 away. Unassigned pads are still physical copper.

* For P13, N13, P14, R13 and P12 form a diamond around the target. The largest step is 0.70711. The forbidden disks overlap because their diameter is 0.850. Every interior position lies within 0.500 of a vertex, by splitting the diamond into two right triangles. No legal through via fits.
* For K3, the ring runs J3, K4, L4, M4, N3, M2, L2, K2 and back to J3. Its maximum step is also 0.70711. The two right-triangle end caps and two 1.0 × 0.5 rectangles cover the interior. The maximum distance to a nearest vertex is bounded by half a rectangle diagonal, 0.55902. Even the open L3 and M3 sites have no legal through-via position.

Consequently neither full-width trace can cross its ring and neither interior can accommodate a current-rule through via. The proof excludes HDI. KiCad also exposes nominal microvia settings of 0.200 diameter and 0.100 drill, but their presence does not establish a supported stack-up or manufacturing capability. Enlarging the board outline alone cannot fix this local geometry. Reconcile the BGA land with its manufacturer drawing, get a fabricator-supported stack-up and escape process including actual annular ring and via-in-pad restrictions, then evaluate routing and return paths against those rules. No clearances were relaxed.
