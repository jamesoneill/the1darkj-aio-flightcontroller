# Nuron B0.3 component review · issues 16 and 7

This unfinished prototype has no qualified production BOM. The audit never edits the inventory. It emits one row for every on-board site, including options and non-fitted pads. All rows remain unqualified. No purchasing, fabrication, assembly, installation or test authority follows from a successful comparison.

## Reproduce

Use the [pinned read-only workflow](../../.github/workflows/nuron-parts.yml) or run from a clean checkout with KiCad 10.0.8.

```sh
set -eu
out=$(mktemp -d)
python3 -B -m unittest discover -s validation -p 'test_parts016.py' -v
kicad-cli sch export netlist --format kicadxml -o "$out/native.xml" hardware/rev-b0/the1darkj-whoop-aio.kicad_sch
python3 -B manufacturing/qualification016/audit.py "$out/native.xml" "$out"
```

Read `summary.json` with `review.csv` and the source XML. The summary records commit, tree and input hashes. The CSV carries the original design fields, native values and DNP state, numbered library pad differences, library hashes, subsystem evidence, candidate categories and review notes. The twelve excluded symbols are the eleven power flags and IF1. The eight zero-quantity sites without a DNP flag are J501, J601 and TP101–106. Other pad-like rows carry a fitted quantity. Reconcile their procurement status individually before preparing any parts count. Fitted sites must remain in the native BOM. The eight unfitted sites must remain excluded. Preserve all 24 explicit DNPs. Their BOM exclusion status is recorded independently, since an exclusion alone cannot establish DNP.

The [U101 and U102 package review](../../integrated/revb0/flightland016/README.md) records the flight MCU and IMU land dimensions, native DRC comparison and remaining process limits.

## U302 camera tap switch

The B0 camera sheet and draft inventory identify the 12-pin TMUX1072RUTR. The manufacturer lists this complete order code in the RUT package. Its pin assignments are on page 3 of SCDS382C. The component audit compares the inventory MPN field with the native export for each site, including empty fields. [TI ordering information](https://www.ti.com/product/TMUX1072/part-details/TMUX1072RUTR) · [TI datasheet](https://www.ti.com/lit/ds/symlink/tmux1072.pdf#page=3)

The [candidate land pattern](../../integrated/revb0/tap016/The1DarkJ_B0_Tap016.pretty/TI_RUT0012A_TMUX1072_DRAFT.kicad_mod) follows drawing 4220310/A, RUT0012A. In the board top view, pin 1 is at upper left. The five side pads on each edge have 0.40 mm pitch, with 1.40 mm between columns. Pins 6 and 12 sit on the vertical centreline 1.70 mm apart. The drawing gives 0.70 × 0.20 mm lands with 0.05 mm corner radii and a matching example aperture for a 0.10 mm stencil. The candidate uses 0.04 mm mask expansion per side, within TI's 0.05 mm maximum for non-solder-mask-defined lands. Check the final mask web, registration, paste release, courtyard and placement orientation with the assembler. Fabrication remains on hold. [TI package, land and stencil drawings](https://www.ti.com/lit/ds/symlink/tmux1072.pdf#page=27)

## Exposed ground pads

[Artery AT32F435/437 V2.12, QFN48 pinout](https://www.arterychip.com/download/DS/DS_AT32F435_437_V2.12_EN.pdf) identifies the centre pad as pin 49. The [flight sheet](../../hardware/rev-b0/sheets/03-flight-imu.kicad_sch) assigns it to ground with VSS pin 47. [ST LD39020 DS9956, page 3, Table 1](https://www.st.com/resource/en/datasheet/ld39020.pdf#page=3) requires its thermal pad on PCB ground. The [AON sheet](../../hardware/rev-b0/sheets/17-ai-aon-supply.kicad_sch) numbers that pad 5 in addition to GND pin 2.

The report requires U101.47, U101.49, U1701.2 and U1701.5 on the single native GND net with matching functions, electrical types and local numbered lands. The nominal 48 versus 49 and four versus five differences remain visible for assembly review. Native XML and library numbers establish the intended connections only. Check actual ground copper, return continuity, exposed-pad geometry, mask registration, stencil apertures, solder coverage and thermal performance independently on the final board.

## Review order

1. Resolve every native conflict first. The program rejects disagreement with the [current draft inventory](../b0-component-inventory-DRAFT.csv), unknown native references, invalid population arithmetic and missing numbered pads in an assigned local library. A missing path or blank footprint remains an explicit gap. An extra pad can be an exposed pad, a mount or a mismatch. Check its required connection, dimensions, orientation, mask and stencil against the package drawing. Matching numbers cannot prove these properties.
2. Compare historical values as written. The [25 source tables](tables.txt) use different column names. The AIO reference takes precedence over the original radio identifier. Mixed value/MPN columns are preserved as values. The [old vision table](../../rev-a5-source/vision/vision-bom.csv) lists SN74LVC1G125DCKR at U304. Keep the [current Nexperia clock study](../../integrated/revb0/clock015/LAND.md) separate. The [sensor table](../../rev-a5-source/sensors/sensor-bom.csv) includes LENS503, an additional optical assembly for U503. No automatic additions or substitutions are permitted.
3. A code-shaped field may be a family, incomplete suffix or placeholder. Blank, SELECT, value strings and pad labels are separate cases. Historical candidates such as U101 and U102 do not fill a blank current MPN. Use the manufacturer ordering table to verify full suffix, electrical grade, package, lifecycle, availability and supplier traceability. Resolve passives for tolerance, DC bias, temperature, power, pulse and ageing where applicable. Keep supplier lot, price, stock and mass unknown until verified.
4. [Manufacturer references](manufacturer.csv) cover all U-designators. The package column is a comparison aid. Pin counts are nominal leads or balls and can exclude exposed pads. Datasheet links from the XML are copied as supplied. The PixArt drawing remains open. See also the [flight register](../../rev-a5-source/flight/source-register.md), [vision register](../../rev-a5-source/vision/source-register.csv), [STM32N6 datasheet](https://www.st.com/resource/en/datasheet/stm32n657z0.pdf), [RF lifecycle review](../../rf/INTERFACE019.md) and [BB51 land review](../../esc/bluejay018/README.md). U321 is an NRND prototype. Its blank footprint and production choice need resolution. No production substitute is selected.
5. Review placement, copper, antenna clearance, assembly and fit on the authoritative PCB after the package review. This report adds no hardware. It supplies no measured mass or energy per flight.
