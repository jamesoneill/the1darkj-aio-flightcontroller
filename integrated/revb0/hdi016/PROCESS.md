# the1DarkJ Nuron AIO Whoop · Rev B0 HDI process study

20 December 2026 · Issues [16](https://github.com/jamesoneill/the1darkj-aio-flightcontroller/issues/16) and [17](https://github.com/jamesoneill/the1darkj-aio-flightcontroller/issues/17) · Draft for engineering review only

## Process selection

**Selected design stack: JLCPCB JLCH06081HN1-1078**, first-order 1+4+1 HDI on Shengyi S1000-2M. On 20 December 2026 the public calculator listed it under **HDI / 6 layers / 0.8 mm / 0.5 oz inner / 1 oz outer**. The template lists single-stage L1–L2 and L5–L6 lasers and a through hole. The 40 × 40 mm design uses four off-pad L1–L2 lasers. Select black solder mask and ENIG for the design. The supplier lists ENIG for 0.20–0.25 mm BGA lands and a 5 × 5 mm minimum HDI board size. Assembly panelisation and tooling remain open. [JLCPCB stack selector](https://jlcpcb.com/pcb-impedance-calculator) · [HDI process and engineering review](https://jlcpcb.com/pcb-fabrication/hdi-pcb) · [Land and finish limits](https://jlcpcb.com/capabilities/pcb-capabilities)

| Copper or dielectric, top to bottom | Calculator construction | Thickness (mm) | Calculator Dk |
|---|---|---:|---:|
| L1 | Outer copper | 0.0350 | |
| L1–L2 | 1078 RC69 prepreg | 0.0784 | 3.99 |
| L2 | Inner copper | 0.0152 | |
| L2–L3 | Core, dielectric only | 0.1500 | 4.35 |
| L3 | Inner copper | 0.0152 | |
| L3–L4 | 7628 RC50 prepreg | 0.2008 | 4.46 |
| L4 | Inner copper | 0.0152 | |
| L4–L5 | Core, dielectric only | 0.1500 | 4.35 |
| L5 | Inner copper | 0.0152 | |
| L5–L6 | 1078 RC69 prepreg | 0.0784 | 3.99 |
| L6 | Outer copper | 0.0350 | |

The catalog labels the finished board **0.79 ± 0.10 mm**. Use 0.69–0.89 mm for the stack's thickness range in the mechanical review. The 11 copper and dielectric layers sum to 0.7884 mm. The calculator uses 50% residual copper on both faces of each core, adjusting 0.0860 mm outer and 0.2160 mm middle nominal prepregs to the effective values above. At the nominal 0.100 mm laser aperture the L1–L2 dielectric-to-hole ratios are 0.784 using the effective thickness and 0.86 using the unadjusted material. Both are below the supplier's 1:1 limit. The fabricator must confirm actual pressing, registration, fill, mask, foil distribution and impedance for the completed artwork. The nominal 0.80 mm project envelope remains in the KiCad general settings. Its separate HDI stack definition contains the calculator copper and dielectric values. KiCad editor defaults for unspecified mask thickness or loss tangent are outside the sourced data.

To reproduce the material selection, open the calculator with the five filters above and select the exact template name. Its identifier is `b43ae2a39d8a42409ab03f8a712aabd0`. The following read-only command compares the public calculator response with the compact selection saved in the [active process profile](process.json). For an offline replay use `--response PATH` with the JSON response to `selectPageImpedanceDefaultTemplate`. No design file is sent by the query.

```sh
python3 integrated/revb0/hdi016/catalog017.py --live
python3 hardware/route_rev_b0_hdi.py --check
```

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
| General multilayer pad spacing | SMD pads on separate nets at least 0.150. Local BGA pad to unrelated trace minimum 0.090. | The inherited B0.3 U1701 DFN land gap is 0.1195. It misses the pad-to-pad minimum by 0.0305 and the black-mask pad-spacing criterion by 0.0105. A 3 mil trace/space capability cannot qualify those lands. |
| General SMD pad dimensions | Minimum 0.250 × 0.250 per general SMD table. The BGA section has its own land limits. | The 51 below-limit lands at U101 and U1501 require a package-specific DFM decision. |

A 0.100 laser and 0.300 land provide 0.0238 nominal radial excess over 0.0762. This number is an artwork margin. It does not establish allowable drill wandering or finished annulus. General mechanical hole-position and component PTH tolerances do not establish laser registration. If the inherited BGA copper were used for a centred 0.100 laser, a 0.250 land would be 0.0024 below the stricter 6 mil diameter increment even though the supplier's rounded metric example permits it. Keeping the landing outside the pad avoids this discrepancy and avoids inferring a solderable land diameter from the package ball size.

## Placed SMD land screen

On the 166-footprint HDI study, KiCad 10.0.8 finds 676 outer copper SMD lands, including the 142 circular Ø0.250 mm U1301 BGA lands. Of the other 534 lands, **51 have a 0.200 mm short dimension**, 0.050 mm below the published general minimum. The totals count physical lands, including unconnected pads. They exclude holes and paste-only apertures.

| Reference | Package | Lands for review | Native copper bounds (mm) |
|---|---|---:|---|
| U101, AT32F435CGU7 | Artery QFN48 | 48 perimeter lands | 0.200 × 0.850 |
| U1501, TPS6282618DMQR | TI VSON-HR DMQ0006A | 3 lands, pins 4–6 | 0.200 × 1.000 |

The BGA rule permits 0.200–0.250 mm circular pads with ENIG. The 48 QFN and three VSON-HR lands are rectangular or rounded rectangular. JLCPCB's separate assembly pitch table and HDI conductor width table give no exception for these two copper land patterns. Increasing the width would also change the adjacent gap. U101 already has 0.199796 mm nominal minimum pad-to-pad. Obtain the manufacturer's artwork-specific acceptance or rework the land pattern or package and recheck the pitch, solder-mask web and assembly process. [JLCPCB rigid PCB capabilities](https://jlcpcb.com/capabilities/pcb-capabilities) · [JLCPCB assembly capabilities](https://jlcpcb.com/capabilities/pcb-assembly-capabilities) · [Artery drawing and nominal clearance](../flightland016/README.md) · [TI TPS6282618DMQR](https://www.ti.com/product/TPS62826/part-details/TPS6282618DMQR)

To repeat on a board revision, run the following with KiCad's Python bindings. The screen uses the effective copper shape in the pad's local axes, including custom-pad polygons. It reports the full outer bounds. Tapered features, local spacing and mask openings need separate geometric checks.

```sh
/usr/bin/python3 -B integrated/revb0/hdi016/screen_smd.py hardware/rev-b0/DRAFT-hdi-escape-NOT-FOR-FABRICATION.kicad_pcb
```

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
