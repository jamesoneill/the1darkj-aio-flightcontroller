# WHOOP AIO A4/P1 — battery reservoir subsection

**Connected input-capacitor circuit only. Main regulation, ESC distribution and protection are unfinished.**

The requested smoothing capacitor is now an explicit electrical connection: C601 pin1(+) connects to VBAT / BAT+ and pin2 connects to GND / BAT−. C602 and C603 are in parallel with it. J601 pad1 is BAT− and pad2 is BAT+, matching the mechanical template's left/right pad assignment.

The updated starting candidate is **Panasonic 6SVPC220MV**, 220 µF, 6.3 V, with 15 mΩ specified ESR and 3.16 Arms ripple rating at 100 kHz/105°C. Its nominal can is 6.3 mm diameter and 5.9 mm high; typical mass is 0.27 g. These component ratings do not establish board current capacity or aircraft endurance [1].

This replaces the earlier 6SVPC220M candidate: the manufacturer's 30 October 2026 catalogue marks that older part as not recommended for new designs. The MV row is not so marked. The historical £1.03 price for the older part must not be carried over as a verified quote for this revision [2].

The footprint is newly drawn from Panasonic's C6 numeric land recommendation: 2.1 mm inner gap,9.1 mm total span and 1.6 mm pad width (two 3.5 mm long pads centred at ±2.8 mm). Positive pad1 is on the left of the footprint and negative pad2 on the right; rotate/place the complete footprint as needed near the rear battery pads while preserving short supply and return loops. Final stencil, courtyard tolerances and solder process still need assembly review [3].

C602 is a nominal 22 µF/10 V ceramic candidate and C603 a 100 nF/10 V candidate. Exact MPNs, effective capacitance and body heights remain open. Local ESC bridge and converter input decoupling must be added in the complete design.

## Boundaries and validation

This sheet has no charger, reverse-polarity circuit, fuse, TVS, current sensor, USB isolation or regulator. It cannot be manufactured as a functioning flight controller. VBAT is intended to feed the four ESC bridges and future power converters. The planned 1S cell and charge ceiling are design assumptions pending final battery choice.

KiCad 10.0.8 ERC reports zero violations. The XML netlist records the actual parallel capacitor connections. No power PCB is routed, no thermal/current capability has been calculated from routing, and no waveform has been measured.

Before release, measure battery insertion transients, motor switching/ripple, low-cell brownouts, capacitor temperature and camera/gyro noise using the actual harness and propulsion. Select capacitance and voltage rating from those results with margin. A 6.3 V rating is not a target for acceptable spikes. A larger or higher-voltage capacitor can require more frame clearance.

Quantity for four AIOs: 4 of each fitted capacitor. All quantities exclude spares. C601's new price and supply are unquoted.

## Sources

[1] Manufacturer exact part: https://industrial.panasonic.com/ww/products/pt/os-con/models/6SVPC220MV

[2] Panasonic SVPC catalogue, 30 Oct 2026, shaded legacy rows identify parts not recommended for new designs: https://industrial.panasonic.com/cdbs/www-data/pdf/AAB8000/AAB8000C256.pdf

[3] Panasonic recommended C6 land geometry and soldering guidance: https://industrial.panasonic.com/cdbs/www-data/pdf/AAB8000/AAB8000COL10.pdf

Manufacturer documents are linked, not redistributed. Local KiCad symbol/footprint snapshots retain their upstream library license.
