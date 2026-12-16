# the1DarkJ Nuron AIO Whoop · Rev B0 HDI process study

13 December 2026 · Issues [16](https://github.com/jamesoneill/the1darkj-aio-flightcontroller/issues/16) and [17](https://github.com/jamesoneill/the1darkj-aio-flightcontroller/issues/17) · Draft for engineering review only

## Process selection

Evaluate **JLCPCB first-order HDI, 1+4+1, with four off-pad laser blind vias** on the retained 40 mm envelope. The inner four layers form the central stack. One build-up layer sits on each face. These four vias occupy only L1 to L2, named F.Cu and In1.Cu in KiCad. This trial uses no buried, stacked or skip vias. The laser openings sit away from the solderable pads. Copper fill, planarisation and front solder mask coverage are required. No via-in-pad process is assumed at U1301.

Use Shengyi S1000-2M FR-4 and ENIG as the review basis. JLCPCB specifies ENIG for BGA copper diameters from 0.20 to 0.25 mm. Its HDI range includes six layers and this board size. The target 0.80 mm overall thickness uses the published ±0.10 mm thickness tolerance, giving a provisional mechanical range of 0.70–0.90 mm. A 40 × 40 mm single board is within the published dimensions. It fails the 30 × 60 mm minimum for a V-cut panel. Determine assembly panelisation separately.

Use 1078 or 1080 RC69 prepreg at the published 86 µm nominal example thickness for the **outer dielectric screen only**. The process table gives a minimum 50 µm pressed prepreg. The FAQ calls for dielectric thinner than laser diameter and also gives 1:1 as the depth limit. Keep the actual L1–L2 dielectric below 100 µm. Nominal depth to diameter is 86/100 = 0.86. A stack with 103 µm outer dielectric would fail this 100 µm laser screen. The example does not establish the finished layer dimensions. The supplier's complete six-layer stack drawing, foil and plating thicknesses, resin flow, registration and controlled impedance remain open.

## What the artwork must meet

Dimensions in mm unless stated. When the tables give rounded metric and mil equivalents, use the larger geometric minimum. Limits below distinguish the manufacturer's published artwork rules from the project's guard margins.

| Feature | Published limit or constraint | Applied to this trial |
|---|---|---|
| Blind aperture | 0.075, 0.100 or 0.125 nominal | 0.100 |
| Capture and target lands | At least 6 mil above hole diameter, 3 mil radial ring | 0.300 on both, ring 0.100 |
| HDI line and space | 3 mil = 0.0762 each, 3.5 mil preferred | Narrowest new track 0.120, others 0.200. Retain 0.200 clearance except for the single P13 lead against P12 and N13, where 0.160 applies. |
| Via edge to other-net track | 6 mil = 0.1524 | Keep 0.200 from the via **land** edge. Separately check hole edge to unrelated copper at 0.250. |
| Blind hole edge to hole edge | At least 0.130 same net or 0.2413 different nets | Require 0.250 for all four and existing mechanical holes. |
| Blind hole to routed edge | At least 14 mil = 0.3556 | Include the Edge.Cuts stroke in the conservative distance check. |
| Copper fill | Laser fill electroplated and planarised. Maximum recess 25.4 µm. | Confirmation by fabricator remains open. Board geometry alone cannot prove fill. |
| General mask screen | Opening to neighbouring track at least 0.090. With 1 oz copper, black or white mask requires at least 0.130 pad spacing. With 2 oz, at least 0.200 for any colour. | Retain black as target. The selected copper and mask process requires confirmation. Screen pad openings to the four covered via lands at 0.090 or greater as well. |
| General multilayer pad spacing | SMD pads on separate nets at least 0.150. Local BGA pad to unrelated trace minimum 0.090. | The separate U1701 pad pairs at 0.1195 require resolution. A change in routing class cannot qualify those lands. |

A 0.100 laser and 0.300 land provide 0.0238 nominal radial excess over 0.0762. This number is an artwork margin. It does not establish allowable drill wandering or finished annulus. General mechanical hole-position and component PTH tolerances do not establish laser registration. If the inherited BGA copper were used for a centred 0.100 laser, a 0.250 land would be 0.0024 below the stricter 6 mil diameter increment even though the supplier's rounded metric example permits it. Keeping the landing outside the pad avoids this discrepancy and avoids inferring a solderable land diameter from the package ball size.

## Independent geometric check

Run from this directory with the matching KiCad 10.0.8 system Python bindings and the generated HDI board path.

```sh
/usr/bin/python3 -B check_lasers.py /path/to/DRAFT-hdi-escape-NOT-FOR-FABRICATION.kicad_pcb
```

The script reads the actual via centres, drill and both land widths, span, mask coverage and nearby geometry. It computes native shape-to-shape clearance and checks the nearest cases by binary search on KiCad collisions. A centre point to skeleton distance can overestimate clearance to a rounded rectangular pad. The independent check includes **all** pads including same-net lands. Mask distances subtract effective front pad expansion from copper clearance.

| Net | Via centre X, Y | Closest SMD copper | Closest pad opening | Closest unrelated trace |
|---|---|---|---|---|
| CAM_PCLK | 115.250, 120.500 | 0.225 | 0.225 | 1.552775 |
| CAM_PCLK | 119.480, 122.530 | 0.260 | 0.210 | 0.237903 |
| CAM_CLK_DISABLE | 110.750, 119.750 | 0.284016 | 0.284016 | 4.312071 |
| CAM_CLK_DISABLE | 117.715, 114.990 | 0.215 | 0.215 | 0.215 |

All four via lands retain the 0.200 mm clearance against pads and unrelated traces. The closest unrelated trace is DEC_SCLK by the enable via. The minimum hole-to-unrelated-copper gap is 0.315, minimum laser hole-to-hole gap 4.462072 and minimum hole-to-outline gap 10.675. All are nominal CAD distances. The screen covers these four vias and their immediate neighbours. It cannot establish complete solder mask conformity, component assembly clearance, signal return quality, DRC acceptance or process yield. Recalculate after any BGA, solder mask, footprint, plane or routing change.

## Hold points

Confirm final microvia lands, dimensions and registration, antipads and reference plane continuity as a single six-layer stack. Evaluate the return path for the layer changes, impedance and coupling, RF separation, ESC current capacity, mass, bow, thermal conditions and battery performance. No measured weight, power saving, pin timing or flight result is available. Keep production and fabrication blocked pending full independent review. No files were submitted to a fabricator.

## Manufacturer sources

1. [JLCPCB HDI fabrication specifications and expanded process parameters](https://jlcpcb.com/pcb-fabrication/hdi-pcb), including “PP options for laser vias”, capture and target rows, 6 mil clearances, tolerances, thickness, fill and surface conditions. Check the 3 mil ring in the table in addition to the rounded 0.15 mm increment in the FAQ.
2. [JLCPCB HDI capability guide](https://jlcpcb.com/help/article/hdi-pcb-capabilities-faq), process table A–H and T, answers 1, 2, 3, 5 and 9. See the [six-layer manufacturing illustration](https://rs.jlcpcb.com/static/image/blog/pcb/6-layer-blind-buried-via-schematic.png) for layer terminology.
3. [JLCPCB general capabilities](https://jlcpcb.com/capabilities/pcb-capabilities), BGA, pad spacing, drill-to-copper, soldermask and finish rows. These constrain the general screen in addition to the HDI-specific limits. The general ink plugging option describes a different process.
