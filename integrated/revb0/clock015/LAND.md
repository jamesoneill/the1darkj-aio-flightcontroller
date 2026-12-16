# Nuron Rev B0 · U304 camera clock buffer land

13 December 2026 · [Issue 15](https://github.com/jamesoneill/the1darkj-aio-flightcontroller/issues/15) · Engineering candidate. Retain the fabrication hold.

This local library applies to **Nexperia 74AUP1G125GW,125** only. It uses the Nexperia SOT353-1 reflow footprint. Do not reuse the historical TI land or the GV package. No other B0 device or private 48 mm placement is qualified by this file.

## Manufacturer inputs

- [Nexperia 74AUP1G125 Rev 11](https://assets.nexperia.com/documents/data-sheet/74AUP1G125.pdf) pp. 2–3, Tables 1–3 and the TSSOP5 pinning view identify GW, its marking and electrical pins. The [ordering table](https://www.nexperia.com/products/analog-logic-ics/logic/buffers-inverters-transceivers/buffers/serie/74aup1g125) lists the full reel code. Preserve the comma in CSV. Stock and pricing are unconfirmed.
- [SOT353-1 package information, 15 November 2022](https://assets.nexperia.com/documents/package-information/SOT353-1.pdf) pp. 1–3, Table 1 and Figs. 1–2 give the package, orientation and soldering drawing. Reflow drawing sot353-1_fr is dated 3 November 2022. The package is nominally 1.25 × 2.00 mm in this rotation. Body limits are 1.15–1.35 × 1.80–2.20 mm. Seated height is 0.80–1.10 mm. Check mould, lead, placement and enclosure tolerances separately.
- [SOT353-1_125 packing information](https://assets.nexperia.com/documents/packing-information/SOT353-1_125.pdf) p. 2, Fig. 2 places pin 1 in Q3/T4 in the carrier. Verify feeder and assembly rotations with the actual supplier and placement equipment. The tape quadrant alone cannot determine a placement-file rotation.

## Native construction

All dimensions are in millimetres. Viewed from above on the front, the footprint origin is the body centre with +x right and +y down. The upper left dot and F.Fab chamfer indicate pin 1. The drawing specifies 1.95 between pad column centres and 0.65 pitch. The cross-column copper gap is 1.20 and the outer copper span is 2.70. The previous screening note interchanged a gap and a pad length. The five copper lands are **0.75 × 0.40** each. The 0.85 dimension belongs to the solder mask opening.

| Pin | Function | B0 net | x | y |
|---|---|---|---:|---:|
| 1 | OE, active low | CAM_CLK_DISABLE | −0.975 | −0.650 |
| 2 | A | DEC_SCLK | −0.975 | 0 |
| 3 | GND | GND | −0.975 | +0.650 |
| 4 | Y | CAM_PCLK | +0.975 | +0.650 |
| 5 | VCC | 3V3_AI_MAIN | +0.975 | −0.650 |

| Feature | Aperture or land | Per-edge margin vs copper | Adjacent gap at 0.65 pitch |
|---|---:|---:|---:|
| Copper | 0.75 × 0.40 | 0 | 0.25 |
| Solder mask opening | 0.85 × 0.50 | +0.05 | 0.15 |
| Paste | 0.65 × 0.30 | −0.05 | 0.35 |

Use concentric rectangular openings, local mask and paste offsets, and a zero relative paste adjustment. For the manufacturer’s 0.125 stencil recommendation, the geometric paste area per pad is 0.195 mm² or 65% of the copper area. Aperture area divided by the ideal straight wall area gives 0.195 / (1.90 × 0.125) ≈ 0.821. Actual stencil thickness, taper, release, print registration, solder mask web and relative registration limits require assembly review for the whole populated board, particularly the BGA. A nominal mask web is not a process capability.

Nexperia specifies a 2.90 × 2.35 occupied area. The **3.20 × 2.70 courtyard** adds a provisional study allowance beyond that area. It also gives 0.25 per side beyond the outer copper edges in x and maximum nominal-tolerance body length in y. The 0.05 courtyard stroke, 0.10 fabrication outline and pin 1 silk dot are drawing choices. Review silk legibility, mask clearance, pick access, package seating, neighbour and frame spacing independently. The library includes no fabricated part, physical model or assembly approval. The schematic substitution has no measured mass, power or efficiency result.

## Reproduction

From the project root use the native KiCad 10.0.8 Python bindings. The first command verifies the saved bytes. Omitting `--check` regenerates only the U304 library footprint. A missing KiCad binding blocks direct native tests.

```sh
python3 -B integrated/revb0/clock015/generate_land.py --check
/usr/bin/python3 -B integrated/revb0/clock015/test_land.py
/usr/bin/python3 -B integrated/revb0/clock015/test_land.py --board hardware/rev-b0/DRAFT-clock-route-NOT-FOR-FABRICATION.kicad_pcb
```

The tests load the library, check effective pad geometry with nonzero trial board defaults, and save and reload temporary placements for four rotations on each side. They reject seven injected changes to numbering, position, copper, mask, paste and device identity. The optional board check also requires the exact U304 project library, device type, native pin assignments and geometry in the actual study. Reading the fixture verifies local geometry only. Complete ERC, DRC, routing, frame fit, output polarity, return path, timing, signal integrity, boot and power-off testing remain independent requirements.
