# Rev A6 ELRS and M10 GNSS integration contract — design NOT implemented

## Two RF systems on a crowded single AIO

The goal is one AIO carrying a 2.4 GHz ExpressLRS UART receiver and a GNSS receiver, alongside four high-current ESCs, an AT32F435 and a STM32N6 AI companion. The GNSS receiver may reside on the main PCB, but the GNSS antenna remains at the top of the canopy on its own suitable ground-plane carrier connected by short 50-ohm coax. The ELRS antenna needs separation from GNSS, motors and noisy clock/switching traces. Avoid a decorative copper antenna with unverified impedance matching.

### Wiring contract to the existing AT32F435

| Existing FC pin | Actual net | External radio direction | Proposed role |
|---|---|---|---|
| PA9, USART1 TX | `FC_ELRS_TX` | FC → ELRS RX | CRSF telemetry |
| PA10, USART1 RX | `FC_ELRS_RX` | ELRS TX → FC | CRSF receiver input |
| PA2, USART2 TX | `FC_GPS_TX` | FC → GNSS RX | GNSS configuration |
| PB0, USART2 RX | `FC_GPS_RX` | GNSS TX → FC | UBX data, validate unusual alternate function mapping |

RF silicon **not yet in the Rev A6 integrated KiCad hierarchy**. Thus these four nets remain single-ended: no receive chain, no testable ELRS radio or GNSS is present. This interface document cannot be substituted for a schematic.

## ELRS hardware reference

Practical reference: [AnyLeaf/elrs-hardware](https://github.com/AnyLeaf/elrs-hardware), MIT-licensed open design using ESP8285, SX1280 and a Skyworks SE2431 front end for its single-radio receiver. Integrate the reference circuit with manufacturer pinouts, decoupling, crystals, RF matching, VDD rails, boot/flash pads and antenna connector; preserve original source attribution. Do **not** take a schematic drawing, delete RF elements and assume it will still bind. The radio firmware target must map correct hardware pins and be flashed and bound on the first prototype.

Required engineering outputs: pin-level schematic; antenna and front-end matching/microstrip calculation based on actual PCB stackup; 2.4 GHz S-parameter/antenna measurement; binding and failsafe tests; emissions and video-interference survey. The reference design is not physically merged into our PCB yet.

## GNSS hardware reference

Candidate u-blox **MIA-M10Q**. Manufacturer application guidance places the RF section away from switching/digital currents; a 5 mm separation from RF components is recommended in its integration manual. A passive antenna can connect directly to the appropriate RF_IN circuit with correct grounding/DC block; no antenna 'must be flat' restriction on the receiver itself, but a conventional ceramic patch radiates best when oriented toward the sky. GNSS cannot provide dependable indoor position estimation.

Requires source-pinned KiCad symbol with all 53 land-grid terminals, actual VCC/V_IO/backup rails, 50 ohm feed line and RF test point strategy, first-fix timing verification near live video/motor electronics, and no back-powering through UART. The RF receiver silicon is not in the schematic yet.

## Integration gate

`NOT CONNECTED / NOT FLIGHT-TESTED`. The exact schematic, RF layout and test evidence are hard fabrication blockers; never advertise these as integrated functions merely because UART pins are reserved.

### Sources
- Betaflight design guidance: https://betaflight.com/docs/development/manufacturer/manufacturer-design-guidelines
- ExpressLRS open receiver reference: https://github.com/AnyLeaf/elrs-hardware
- GNSS manufacturer integration manual: https://content.u-blox.com/sites/default/files/documents/MIA-M10Q_IntegrationManual_UBX-21028173.pdf
