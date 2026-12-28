# U1101 · MIA-M10Q · draft land review

The [u-blox integration manual UBX-21028173 R04, §4.5.1 and Figure 34](https://content.u-blox.com/sites/default/files/documents/MIA-M10Q_IntegrationManual_UBX-21028173.pdf#page=81) recommends a 4.50 mm square body with a 0.50 mm grid. The circular lands and paste apertures measure 0.270 mm in diameter. A 0.050 mm radial mask expansion gives a 0.370 mm opening. Adjacent pads have a nominal 0.230 mm copper gap and 0.130 mm mask web. Confirm the suggested 100 µm stencil and paste process with the assembler. The 5.10 mm square courtyard and A1 markers are drafting choices.

The [u-blox data sheet UBX-22015849 R08, Figure 2 and Table 10](https://content.u-blox.com/sites/default/files/documents/MIA-M10Q_DataSheet_UBX-22015849.pdf#page=9) gives a depopulated 9 × 9 array viewed from above. Rows omit I. A1 lies at (−2, −2) mm and J9 at (+2, +2) mm. The KiCad 10.0.8 XML matches all 53 pad identifiers and function names.

**Original electrical findings** came from the land review. Table 10 directs the designer to join D2 and E2, and ground F9 and G7. Notes 17 and 18 recommend separate 0 Ω links to ground for variant compatibility. The original XML left all four open. The [B0 schematic revision](../gnss067/) corrects these connections and adds R1103 and R1104 to the draft inventory. Their physical placement and routing remain outstanding. The footprint has no embedded shorts.

B1 and J4 share +3V3_GPS. J6 is open for 3.3 V operation. A4 is open and A5 grounded with the optional external RTC unused. G1 TX feeds FC_GPS_RX and H1 RX receives FC_GPS_TX. B9 carries GPS_RF_IN. Confirm ordering variant and RF return, isolation, escape and antenna geometry before use. This candidate grants no fabrication approval.
