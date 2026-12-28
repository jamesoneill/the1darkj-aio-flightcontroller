# B0.3 placement capacity · #17

**The current parts cannot fit under the existing rectangular spacing rules.** Even an ideal rearrangement of 454 known components on the two faces falls short by at least **93.03 mm²**. This is an optimistic lower bound. It excludes the 42 fitted footprints flagged out of placement files, the seven missing land files and every non-fitted entry. The 40 × 40 mm envelope remains the target. No part, assembly rule, board outline, mechanical reservation or copper rule has changed.

## What the numbers mean

The [placement study](../../place_rev_b0_study.py) works inside a 38 × 38 mm square per face and excludes four 6 × 6 mm mounting squares per face. Each inner corner loses a right triangle with 0.5 mm legs. This leaves 2,599 mm² across the two faces before spacing. The existing screen requires at least 0.15 mm between axis-aligned envelopes in either X or Y, also at the mount reservations.

Treat each rectangle as expanding by half that gap on every side. The expanded interiors cannot intersect. Give them the entire expanded square, even the cut corners. The two-face area available to these expanded boxes is at most

\[
2\left(38.15^2 - 4 \times 6.15^2\right) = 2608.265\ \mathrm{mm}^2.
\]

For any orientation of a footprint with native courtyard area \(A\), its enclosing rectangle has \(WH \ge A\) and \(W+H \ge 2\sqrt{A}\). With gap \(g\), its expanded area is at least \((\sqrt{A}+g)^2\). Summing these lower bounds permits perfect packing and arbitrary side assignment. Rotation cannot defeat this bound.

| Coverage | Sites | Minimum required mm² | Maximum available mm² | Shortfall mm² |
|---|---:|---:|---:|---:|
| Components with known lands and placement enabled | 454 | 2,701.294 | 2,608.265 | 93.029 |
| Also omit all J and TP references and drop the mount gap | 451 | 2,640.779 | 2,622.845 | 17.934 |
| Include every fitted site with a known land | 496 | 2,917.482 | 2,608.265 | 309.217 |

The second row deliberately drops the three U.FL sockets with polygonal courtyards, which the older rectangular parser cannot read. None of the omissions is an approved design change. A separate check with zero additional gap finds 2,613.068 mm² of native fitted polygons against 2,599 mm². That comparison depends on retaining the bare pad courtyards. All figures omit route escape, thermal and antenna separation, mechanical access and optical restrictions.

## Reproducing the screen

Use the KiCad 10.0.8 Python environment from the project root.

```sh
d=hardware/routing017/capacity
python3 -B "$d/check.py" > measured.json
diff -u "$d/result.json" measured.json
```

[The checker](check.py) uses the native CAD footprints on the partial board for placed sites and the inventory files for missing placements. It cross-checks each polygon area against the signed sum over consecutive vertices. The [result](result.json) includes the board and inventory digests, every missing file, coverage groups, area by schematic sheet and the largest land families. These groups overlap. U1101, for example, contributes to both fitted and pending rows. Raw footprint drawing dimensions, KiCad's native polygon vertices and padded API bounding boxes differ. This check uses the vertices directly. A separate library-only cross-check gave 2,613.068 mm² to three decimals and the same bound for 454 parts.

## Where the space goes

1. The four ESC channels occupy 688.22 mm² of fitted polygons. The 24 power FETs account for 330.49 mm² within that total. Review neutral sensing, thermal paths and loop geometry together with any proposed package changes.
2. The 190 stock 0402 resistors, 105 stock 0402 capacitors and 45 stock 0603 capacitors account for 692.33 mm² across multiple sheets, including ESCs. Review eligible groups against actual manufacturer lands, voltage derating, dissipation, assembly tolerances and the fabricator's limits.
3. The [candidate AI hold-up bank](../../../docs/AI-MAIN-RETENTION-037.md) needs measured shutdown and energy evidence. C3001 intersects the opposite-side projection of every front [GNSS candidate](../../../integrated/revb0/gnss067/). Moving it changes local access without reducing the total area.
4. Keep the pilot, receiver, video, GNSS and all four ESCs in the design. Preserve mounting, test access and the existing rules while evaluating alternatives. Re-run the bound after each reviewed change, then require a complete native layout, routing, ERC, DRC and independent review. An area surplus alone cannot demonstrate fit.

No impact on mass or power from this analysis. Fabrication, procurement and powered tests remain on hold.
