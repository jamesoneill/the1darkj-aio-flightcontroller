# Flight MCU and IMU package review for issue 16

U101 and U102 retain their reference, placement, orientation, numbering and schematic connections. The board studies use the [two new candidate footprints](The1DarkJ_B0_Flight016.pretty/). The package comparison starts at `7414081`, and the changes also integrate the subsequent schematic-grid repair. All four assemblies remain on hold.

## U101, Artery AT32F435CGU7

Artery supplies a V1.2 schematic and PCB library. The `AT32F435CxU7.elibz` device and `QFN-48_L6.0-W6.0-P0.40-BL.pcbdoc` agree on rectangular copper, including the centre pad. The archive SHA-256 is `202001d8d3ac11b4aada97ef9d35dfdafa7260eaa21ae1b28f62b029e2ef3e3c`. The project footprint uses those dimensions converted from mils and rounded to KiCad's 1 nm grid. Its graphics and courtyard are project-specific. [Artery product and resources](https://www.arterychip.com/en/product/AT32F435.jsp) · [V1.2 component library](https://www.arterychip.com/download/JLCEDA/AT32F435_SCH_PCB_Lib_V1.2.zip)

| Feature | Artery input | B0 candidate |
|---|---|---|
| Perimeter land | 33.4646 × 7.874 mil | 0.850001 × 0.200000 mm |
| Row offset from centre | 117.126 mil | 2.975000 mm |
| EP, pin 49 | 124.803 mil square | 3.169996 mm square, connected to GND |
| Peripheral mask and paste | 2 mil mask expansion and zero paste expansion | 0.0508 mm mask expansion and copper-sized paste |

The manufacturer coordinates round the along-edge land centres individually. The smallest resulting edge gap is **0.199796 mm** against the **0.200 mm** project rule. KiCad 10.0.8 emits no clearance marker at these pads. The drawn gap still has no manufacturing margin. Confirm etch tolerance, mask web and registration on the selected stack before considering an allowance. The four existing 1.2 mm square paste windows on the EP give approximately 57% nominal coverage. The selected aperture pattern, thermal connection and achieved solder coverage require assembly review. The QFN48 pinout identifies pin 1 orientation and pin 49. [Artery datasheet](https://www.arterychip.com/download/DS/DS_AT32F435_437_V2.12_EN.pdf#page=34)

## U102, TDK ICM-42688-P

The old 0.625 × 0.350 mm generic lands cite an ST sensor. TDK specifies land dimensions equal to the LGA terminals. The new rectangular copper uses the nominal 0.475 × 0.250 mm dimensions, 0.5 mm pitch and the 1.1625 and 0.9125 mm row offsets. The top-view A1 mark sits beside pin 1 at upper left. The four side terminals and three end terminals per edge follow the package drawing. Nominal mask expansion is 0.05 mm per side. The candidate interprets TDK's 90% stencil opening guidance as an area ratio. Its separate paste rectangles preserve the land aspect ratio. Confirm the aperture convention, thickness and release with the assembler. Check alignment to FRONT on P1-001, including pitch and roll responses with propellers removed. [DS-000347 rev 1.8, section 10.2, pp. 55–56](https://invensense.tdk.com/wp-content/uploads/2020/04/ds-000347_icm-42688-p-datasheet.pdf#page=55) · [AN-000393 rev 2.0, figure 2 and section 2.3](https://invensense.tdk.com/wp-content/uploads/documentation/AN-000393_TDK-InvenSense-IMU-PCB-Design-and-MEMS-Assembly-Guidelines.pdf#page=7)

## Native comparison

KiCad 10.0.8 checked each study before and after the two assignments, with its matching schematic/project name, the same rules, all severities, all track errors and schematic parity. All 463 native nets and 1,695 endpoints, functions and electrical types matched. Each study went from 57 clearance markers to three. The 44 former U101 markers were at 0.1800 mm. U102 accounted for six at 0.1500 mm and four at 0.1750 mm.

| Study | Open connections before and after | Parity findings before and after |
|---|---:|---:|
| Partial placement | 405 | 514 |
| Clock | 407 | 217 |
| HDI | 405 | 217 |

Each native DRC returned exit 5, 711 warnings and five ignored checks. All three remaining clearance markers are between the U1701 ground paddle and pins 1, 3 and 4. The 0.1195 mm gap also falls below the 0.150 mm general multilayer pad-spacing screen in the proposed HDI process. ST's drawing specifies a 0.02 mm position tolerance. Resolving the copper, mask and placement tolerances needs a specific supplier and assembler or a reviewed power design change. Hardware mass and battery energy per flight remain unmeasured. [ST DS9956 rev 6, figure 29](https://www.st.com/resource/en/datasheet/ld39020.pdf#page=18) · [Project HDI process screen](../hdi016/PROCESS.md)

Run these checks from the repository root with KiCad 10.0.8 and the pinned RF submodule available. The HDI control script requires a new output directory.

```sh
python3 -B hardware/assemble_rev_b0.py
python3 -B hardware/route_rev_b0_clock.py
python3 -B hardware/route_rev_b0_hdi.py --check
python3 -B -m unittest discover -s validation -p test_parts016.py -v
python3 -B integrated/revb0/hdi016/compare_rules.py /tmp/nuron-flight-lands-drc
```
