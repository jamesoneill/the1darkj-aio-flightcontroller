# Nuron AIO Whoop Rev B0 · Two HDI camera connections

13 December 2026 • [Issue 16](https://github.com/jamesoneill/the1darkj-aio-flightcontroller/issues/16) • partial routing evaluation • keep unpowered

The 40 mm study now connects the earlier clock island to both intended processor balls. This is continuity in KiCad. Supply feed, ground return, sequencing, clock timing and BOOT1 sampling still require engineering work. Keep the conventional [clock study](../clock015/ROUTING.md) as the comparison case.

## Layout choice

The candidate uses two separate F.Cu to In1.Cu lasers per net. Neither via sits on a component land. The escapes exploit unpopulated *grid positions* in the actual BGA rather than a pad marked NC. All physical no-connect pads remain intact. The source for coordinates is [escape.json](escape.json). Dimensions below are in millimetres and positions are absolute PCB coordinates.

| Signal | Front entry | In1.Cu endpoints | Connected set | Added planar length |
|---|---|---|---|---:|
| Camera clock | P13 to the empty N12 grid position | (115.25, 120.50) to (119.48, 122.53) | U1301.P13, U304.4, R309.1 | 6.625092 |
| Clock disable | K3 to midway between empty L3 and M3 | (110.75, 119.75) to (117.715, 114.99) | U1301.K3, U304.1, R308.1 | 9.686657 |

The clock reaches U304.4 after a 45° front jog. The enable returns at the R308 elbow. The last two front segments next to R308 become three. The final 0.04950 mm diagonal connects to the existing vertical line at X 117.68. The other 41 parent segments remain unchanged. Nine additional segments and the extra front segment produce 53 total, 48 front and five inner. The table counts the nine additional segments only. The total planar length of the disable net, including the revised R308 lead, is 16.938347 mm. The clock totals 9.013473 mm. Laser depth is excluded. No delay or impedance is inferred.

The first HDI pass had the last disable via at (117.720, 115.370). Both the L2 route and the via projected onto L320.1 on the rear. The revised elbow moves the via to (117.715, 114.990), giving a 0.310 mm gap in projection and retaining at least 0.215 mm from foreign tracks. The revised L2 connection passes below U1301.B14 (N657_UART_TX) and still crosses CAM_D4, CAM_D7 and DEC_SCLK in projection. Three front segments still project over L320.1. Evaluate the entire switch loop, reference conductors and component locations before accepting the control route. Geometric projection cannot determine coupling.

## Geometry and limits

On the current 0.50 mm grid, the P13 lead runs diagonally between N13 and P12. With 0.25 mm land diameter and a 0.12 mm track, nominal edge spacing is 0.50 / √2 − 0.125 − 0.060 = 0.168553 mm. This exceeds the scoped 0.16 mm rule by just 0.008553 mm. This arithmetic uses nominal artwork. It cannot establish etch tolerance, solder mask registration or production yield. Re-evaluate the lead if the BGA land changes. The project keeps the 0.20 mm width and clearance defaults elsewhere.

| Minimum in this study | KiCad geometry result | Location |
|---|---:|---|
| P13 lead to its two neighbours | 0.168553 | N13 and P12 |
| Other new escape traces (excludes revised R308 elbow) | 0.275 | K3 lead near J3 |
| R308 replacement tracks to unrelated copper | 0.230 | Enable to DEC_SCLK |
| Via land to a pad | 0.215 | Enable exit by R308.1 |
| Via land to a nominal front pad mask opening | 0.210 | Clock exit by U304.4 |
| Via land to an unrelated trace | 0.215 | Enable exit by DEC_SCLK |
| Laser hole to unrelated copper | 0.315 | Enable exit by DEC_SCLK |

The native audit searches the collision threshold of the actual KiCad copper shapes. Rounded rectangle centreline distances alone can overstate edge spacing. The mask calculation includes positive pad mask expansion. It excludes via openings and fabrication allowances. Confirm actual mask coverage, plating, fill, planarisation, laser registration and stack-up for all sites against the [process candidate](process.json). The 0.30 land and 0.10 laser give a **nominal** 0.10 annulus before tolerances. No via-in-pad, stacked vias or through vias are part of these two routes.

The In1.Cu signals have no verified return plane. Reserve and evaluate a continuous In2.Cu reference and a short return path at each transition before relying on this routing. The N12 exit folds back under the P13 lead. Review adjacent-layer coupling, the route under the BGA power region, the existing high-impedance enable section parallel to decoder SCLK, and the local U304 ground island. Real delay, skew, rail loss with enable held active, boot, EMI, current, thermal behaviour, mass and endurance remain unverified.

## Reproduce

Run these commands from the source root with KiCad 10.0.8 and matching Python bindings.

```sh
base=hardware/rev-b0/DRAFT-clock-route-NOT-FOR-FABRICATION.kicad_pcb
study=hardware/rev-b0/DRAFT-hdi-escape-NOT-FOR-FABRICATION.kicad_pcb
/usr/bin/python3 -B integrated/revb0/hdi016/test_escape_native.py "$base" "$study"
kicad-cli pcb drc --severity-all --exit-code-violations --format json -o /tmp/nuron-hdi.json "$study"
```

The first command checks actual KiCad connections, native geometry, prior copper, drilled spans and 21 deliberate copper changes on disposable copies. Native open items decrease from 407 to 405 on the same component population. The second command independently checks the project-specific constraints and is expected to report unresolved violations. Keep the matching .kicad_pro and .kicad_dru beside this board. Neither command confers fabrication approval.
