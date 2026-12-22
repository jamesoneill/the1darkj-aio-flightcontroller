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
| General multilayer pad spacing | SMD pads on separate nets at least 0.150. Local BGA pad to unrelated trace minimum 0.090. | The previous U1701 ST DFN gap of 0.1195 missed this limit by 0.0305. The [replacement TI DBV land](../aon013/REVIEW016.md) has 0.350 copper gap and 0.210 nominal mask web. |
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

## Alternative processes and packages for issue 16

Retain JLCH06081HN1-1078 for the design study. The following public specifications leave the 51 narrow lands open for review.

| Fabricator | Published process | Conflict with the current artwork |
|---|---|---|
| Würth Elektronik Circuit Board Technology | Stock six-layer ENIG stack HDI6_1-4-1_092_17_2V13 is 0.924 mm ±10%, with 30 µm outer copper, 17 µm inner copper and 65 µm outer prepreg. Its HDI rules show a 0.100 mm microvia with 0.300 mm lands. The QFP example uses 0.200 mm rectangular lands at 0.400 mm pitch and a 0.070 mm mask web. | Black mask requires a plant-specific agreement. The QFP example does not establish QFN or DMQ acceptance. The 0.300 mm legend-to-copper rule exceeds the 0.189006 mm measured at the rear Q2801/Q2802 marks. Switching would also change finished thickness and copper weights. [Stack drawing](https://www.we-online.com/files/pdf1/en_hdi6_1-4-1_092_17_2v13.pdf) · [Microvia dimensions](https://www.we-online.com/files/pdf1/design-rules-poster-hdi-microvia-cbt-en.pdf) · [QFP land example, p. 6](https://www.we-online.com/files/pdf1/design-guide-hdi-cbt-en.pdf#page=6) · [Mask and legend rules, pp. 7–8](https://www.we-online.com/files/pdf1/basic-design-rules-0423-cbt-en.pdf#page=7) |
| Aivon | Six-layer HDI range includes 0.8 mm, black mask and ENIG. Its QFN study describes 0.150 × 0.600 mm peripheral lands on 0.300 mm pitch. | Black requires a 0.127 mm mask web. The U101 minimum is 0.199796 − 2 × 0.0508 = 0.098196 mm, short by 0.028804 mm. The QFN study gives no process acceptance for the two installed packages. [Six-layer HDI](https://www.aivon.com/manufacturing-insights/6-layer-hdi-pcb/) · [QFN land pattern](https://www.aivon.com/blog/pcb-assembly/manufacturing-process-study-for-03-mm-pitch-qfn-packages/) · [Mask rules](https://www.aivon.com/advanced-pcb-manufacturing-capability.html) |

**U101.** The AT32F435CGT7 LQFP48 retains the 1 MiB flash and pins 1–48 of the CGU7. It has no ground paddle. The LQFP body is 7 × 7 mm with 9.2 mm maximum lead span and 1.60 mm maximum height, compared with 0.90 mm maximum height for the QFN. Artery's V1.2 footprint for `AT32F435CxT7` gives 48 oval 0.2700 × 1.5011 mm lands, a 0.22784 mm minimum adjacent copper gap and a 9.99998 mm square land envelope. The current FC region is 9.5 mm wide. With pin 1 aligned at the current U101 origin, the larger lands touch copper at U102, C1330, Y101, C1603, U2101 and C2101. [Artery pin drawings, p. 34, and package dimensions, pp. 114–116](https://www.arterychip.com/download/DS/DS_AT32F435_437_V2.12_EN.pdf#page=34) · [Artery V1.2 land library](https://www.arterychip.com/download/JLCEDA/AT32F435_SCH_PCB_Lib_V1.2.zip)

On the control-routing board at `eb5eacd`, the largest empty axis-aligned square was 7.870 mm on the front and 7.375 mm on the rear with U101 removed. The calculation used each same-face courtyard including its stroke (copper bounds where absent), 0.15 mm spacing, the four 6 mm square mount reservations and a 1 mm edge inset. Sweeping the obstacle boundaries and the intervals between them covers continuous X/Y positions. These are upper bounds for that packing model because the calculation omitted the corner chamfers and candidate assembly allowance. A separate 0.025 mm grid trial found space for a 10.50 mm square on the rear at (133.525, 123.025) after moving both 470 µF reservoir capacitors C3001 and C3002. That trial reserved the chamfers, underside optics, placed anchors and existing rear tracks and vias. Changing sides requires a new crystal loop to front-side Y101, local bypass and ground returns, capacitor routing and frame-height review. Component mass and energy-per-flight changes remain unmeasured. [Control-routing board](../../../hardware/rev-b0/control-routing/DRAFT-control-routing-NOT-FOR-FABRICATION.kicad_pcb) · [Placement limits](../../../hardware/place_rev_b0_study.py)

**U1501.** TI lists the fixed 1.8 V, 3 A TPS6282618 only in DMQ. Suffixes R and T change reel quantity. A redesign candidate is TPS628303ADRLR, an adjustable 2.25–5.5 V, 3 A buck in SOT583. TI draws eight 0.300 × 0.670 mm lands on 0.500 mm pitch. Its pin order is VIN, GND, MODE, FB, VOS, PG, SW, EN. The circuit needs a feedback divider, a defined MODE level, a separate output sense and new VIN/ground, switch and enable routing. The existing enable trace reaches DMQ pin 1. Soft-start timing, power-good behavior, load transients and shutdown must be reviewed against the AI rail before this part can replace U1501. The 3 A figure is the IC rating. Board current capacity remains unmeasured. [Installed device and reel variants](https://www.ti.com/product/TPS62826/part-details/TPS6282618DMQR) · [Device options and pin functions, pp. 3–4](https://www.ti.com/lit/ds/symlink/tps628303.pdf#page=3) · [TI DRL0008A land pattern](https://www.ti.com/lit/ds/symlink/tps628303.pdf#page=36)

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
