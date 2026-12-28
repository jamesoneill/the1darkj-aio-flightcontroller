# Nuron B0 · #67 · GNSS ordering and strap review

**Fabrication and purchasing remain on hold.** The [schematic overlay](overlay.py) corrects the four reserved contacts in the B0 sheet. The receiver, both jumpers and antenna socket are still absent from the cumulative PCB. The archived A7 source remains unchanged.

**U1101 candidate** retains the schematic value `MIA-M10Q` and records ordering code **MIA-M10Q-00B** separately from candidate type **MIA-M10Q-00B-02**. The professional-grade Q version includes the TCXO, LNA and SAW filter. Standard UART navigation needs no carrier-phase raw output, the option associated with -01B. The [R08 data sheet, tables 23–25](https://content.u-blox.com/sites/default/files/documents/MIA-M10Q_DataSheet_UBX-22015849.pdf#page=23) distinguishes the ordering code from the hardware/firmware revision. The [6 May 2026 notice](https://content.u-blox.com/sites/default/files/documents/MIA-M10Q-IP_IN_UBXDOC-304424225-21328.pdf) identifies -00B-02 with ROM SPG 5.10 at initial production. Confirm reel, lot, type and first-article firmware. A shared ordering code alone cannot guarantee the revision.

## Wiring

The pre-change native netlist left all four pins open. Follow [UBX-22015849 R08, table 10 and notes 17–18](https://content.u-blox.com/sites/default/files/documents/MIA-M10Q_DataSheet_UBX-22015849.pdf#page=10).

| U1101 | B0 draft schematic | Reason |
|---|---|---|
| D2 and E2 | Direct two-pad net `GPS_RESERVED_D2_E2` | Isolated from supplies, ground and other signals |
| F9 | `GPS_F9_LINK` via fitted R1103, 0 Ω to GND | Future dual-band compatibility |
| G7 | `GPS_G7_LINK` via fitted R1104, 0 Ω to GND | Crystal-based variant compatibility |

Keep the two module-side links independent. Both must ground their respective pins on this build. Recheck the data sheet before any variant change. Leave C1, C5, D9, E7, G9, J1–J3 and J7 open. B1 and J4 share +3V3_GPS, J6 remains open for 3.3 V I/O. C7 and J5 stay open.

## Parts and assembly

- The [MIA-M10Q series](https://www.u-blox.com/en/product/mia-m10-series) uses a 4.50 mm square 53-contact S-LGA. The project draft follows the [R04 manual, figure 34](https://content.u-blox.com/sites/default/files/documents/MIA-M10Q_IntegrationManual_UBX-21028173.pdf#page=81) with 0.50 mm pitch, 0.270 mm circular copper and paste, and 0.370 mm mask openings. R04 predates -02. Confirm the land, A1 orientation, escape and stencil with the assembler. [R08 §§6–8](https://content.u-blox.com/sites/default/files/documents/MIA-M10Q_DataSheet_UBX-22015849.pdf#page=19) lists 70 mg typical, MSL 3 and 1,000 units per sealed A1 reel.
- The inventory includes two [Panasonic ERJ2GE0R00X](https://industrial.panasonic.com/ww/products/pt/general-purpose-chip-resistors/models/ERJ2GE0R00X) jumpers per board, 0402 imperial, 1.00 × 0.50 mm, 1.60 mg typical combined. [ERJ2G jumper ratings](https://industrial.panasonic.com/cdbs/www-data/pdf/RDA0000/AOA0000C301.pdf#page=2) specify ≤50 mΩ and 1 A rated.
- [Panasonic's 1005 example](https://industrial.panasonic.com/cdbs/www-data/pdf/RDM0000/DMM0000COL17.pdf#page=1) gives 0.50–0.60 mm gap, 1.40–1.60 mm span and 0.40–0.60 mm width. The [draft land](../lands016/Nuron_Packages016.pretty/Panasonic_ERJ2G_Jumper_DRAFT.kicad_mod) uses a pair of 0.50 × 0.50 mm pads at x = ±0.51 mm for 0.52/1.52/0.50 mm. The project's stock R_0402_1005Metric gives 0.48/1.56/0.64 mm. The draft uses the supplier example and awaits assembler review.

## Future first-article checks

The native netlist and WHOOPB0DEV compile probe assign USART2. U101 PA2 pin 12 drives H1, and G1 drives U101 PB0 pin 18. [R08 §5.3](https://content.u-blox.com/sites/default/files/documents/MIA-M10Q_DataSheet_UBX-22015849.pdf#page=18) specifies 38,400 baud 8N1 with NMEA output and UBX/NMEA input. Safe boot uses 9,600. With no backup supply, verify cold-start discovery, UBX configuration acknowledgments, navigation output and recovery after power loss. Port selection alone does not establish runtime behaviour.

Keep the passive external antenna path in `rf/INTERFACE019.md`. B9 has an [internal DC block and 50 Ω input](https://content.u-blox.com/sites/default/files/documents/MIA-M10Q_IntegrationManual_UBX-21028173.pdf#page=8). R1102 remains in the RF path to J1101. C6 and H9 remain open with no active antenna bias. Verify the RF link and connector launch on the actual stack-up, continuous ground return, coax loss, radiator orientation, carrier ground plane and sensitivity with VTX, ELRS and motors active. The two strap jumpers confer no RF qualification or fabrication approval.

## Placement screen

The [grid search](fit.py) reads the cumulative board in KiCad 10.0.8 and checks a 0.25 mm grid in the existing placement envelope. It uses native courtyard bounds, or the non-text bounding box when a courtyard is missing, 0.15 mm spacing and 6 mm square mounting reservations. U1101 has a 5.19 mm square measured envelope around a nominal 4.50 mm body. J1101 has four trial rotations. The [results](fit.json) describe alternative site origins.

| Board face | U1101 centres | J1101 poses | U1101 centres clear of opposite features |
|---|---:|---:|---:|
| Front | 46 | 368 | 0 |
| Rear | 283 | 1,534 | 0 |

All 46 front body projections intersect the envelope of rear C3001. Of 283 rear projections, 193 intersect C601 and 81 intersect M2 pad TP200. Counts by reference can overlap. Opposite-side projections flag potential coupling or access issues for review. The shortest same-side separation between compatible module and connector origins is 4.75 mm on each side. This distance says nothing about routed RF length. No site is selected. The screen omits route escape, returns, link and bypass placement, coax access, height, the remaining components and electrical isolation.

## Reproduction and limits

Export each root schematic with `kicad-cli sch export netlist --format kicadxml`, using [the #66 tip](https://github.com/jamesoneill/the1darkj-aio-flightcontroller/commit/54bd4aa654733f44eab940bebfa4178c2163bd34) as before.xml and this revision as after.xml. Run from the project root with KiCad 10.0.8 and its Python module available.

```sh
python3 integrated/revb0/gnss067/compare.py before.xml after.xml
python3 rf/test_interface019.py after.xml -v
python3 integrated/revb0/gnss067/fit.py > measured.json
diff -u integrated/revb0/gnss067/fit.json measured.json
```

The native comparison preserves 1,691 terminals, changes four and adds four. The design has 462 nets and 1,699 terminals. Native ERC still reports 10 errors and 17 warnings, including the existing U1101.A5 warning. The PCB still contains 164 of 503 fitted entries, with 346 opens and 203 reported schematic parity findings. Seven fitted entries lack local footprint files. The separate 37-site test fixture still has four U1004 clearance failures. Keep the existing project limits and independent release hold.
