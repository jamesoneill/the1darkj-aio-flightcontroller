> Historical allocation note. See [B0.3 connected schematic and open qualification items](INTERFACE019.md) and [hosted receiver replay](NURON-RX-19.md) for the current review.

# Rev B0 RF/GNSS implementation and completion plan — issue #4

Updated 11 December 2026 against integration `532f879f7d58da1a831ba4c8ba548c7789764eaf`.
This is unfinished engineering prototype source. Fabrication, purchasing and flight remain blocked.

## Current implementation

The consolidated B0 hierarchy includes RF006's 46-component pad-net adaptation, supply007's dedicated nine-component buck-boost candidate, and the MIA-M10Q sheet. Earlier A6/reference-only descriptions below are historical. The actual RF value is **SX1281**, with ESP8285 and SE2431L. The reference PCB routing, ESP provisioning antenna geometry and RF matching geometry have not been transferred or qualified.

| Interface | Actual connected endpoints | Evidence/limit |
|---|---|---|
| CRSF telemetry | AT32 U101 pin 30 PA9 → `FC_ELRS_TX` → ESP U1003 pin 25 U0RXD | Source, assembled sheets and fresh native netlist agree |
| CRSF pilot input | ESP U1003 pin 26 U0TXD → `FC_ELRS_RX` → AT32 U101 pin 31 PA10 | Connectivity only; no binding or failsafe bench test |
| GNSS configuration | AT32 U101 pin 12 PA2 → `FC_GPS_TX` → MIA U1101 H1 RX | USART2_TX MUX7 is documented in Artery RM Table 6-1 |
| GNSS data | MIA U1101 G1 TX → `FC_GPS_RX` → AT32 U101 pin 18 PB0 | USART2_RX MUX6 is documented in Artery RM Table 6-2; not a successful target build |
| Radio supply | U670 TPS63802DLAR pin 10 VIN and pin 1 EN → `VBAT`; pin 6 VOUT → `+3V3_ELRS`; pin 2 MODE → GND | Dedicated always-on schematic candidate; no intentional AI enable; shared supply faults and UART back-power still unvalidated |
| GNSS supply | `+3V3_FC` → FB1101 → `+3V3_GPS` → U1101 B1 VCC/J4 V_IO | No AI rail in this path; effective filtering and transient margin unmeasured |
| GNSS antenna | Passive antenna on external carrier via `GPS_RF_COAX` | No active-antenna bias circuit; controlled impedance, carrier/ground plane and coexistence remain unqualified |

Supply007 nominal divider calculation is 0.5 × (1 + 511/91) = **3.3077 V**. This is arithmetic from candidate resistor values, not a measured rail specification, current rating or endurance result. TI's device rating does not establish the capacity of this board. Radio mass, antenna mass, current waveform, battery energy per flight and GNSS performance remain unmeasured. This issue changes no circuitry or installed parts, so it establishes no physical mass/power saving.

## Implemented verification

`rf/verify_integrated.py` reads actual pin-wire-label connectivity in four source sheets and their four generated copies, and verifies their presence in the consolidated hierarchy. It checks 58 critical endpoints: crossed CRSF/GNSS UARTs, RF SPI/control pairs, ESP package-pin/GPIO crosswalk, all selected receiver supply pins, battery-tied regulator enable, the GNSS supply path and six manufacturer-identified frontend NC pads. Skyworks 202410L Figure 2/Table 1 identifies U1006 pads 3, 4, 5, 7, 8 and 17 as NC/DNC, matching RF006's existing opens. The optional `--native-netlist` checks the same requirements against an independently exported KiCad XML netlist. The check does not regenerate files, substitute for native ERC, or qualify unexamined RF pins.

`rf/verify_reference.py` retains the pinned Git submodule/license check and now invokes current connectivity checks instead of requiring the receiver to be absent. If the upstream checkout is populated, exact original CAD Git blob hashes and the reproduced pad map are verified. With an empty submodule it explicitly reports the missing source; this local run did not replay upstream extraction.

Eleven tests at `validation/test_rf_contract.py` are reached by existing CI discovery. They reject swapped CRSF or GNSS UARTs, AI-powered receiver rails, an AI-controlled regulator enable, wrong SPI clock, stale silicon identity, duplicated native-netlist endpoints, missing native component values and absent/connected NC pads, while accepting the current source/assembled hierarchy. No extra network dependency was added to CI.

## Firmware crosswalk and build blockers

The [upstream Generic 2400 Diversity PA target](https://github.com/ExpressLRS/Targets/blob/c93edbcc6db36fd6d83f0b3f98f9bc3fe4c405b1/RX/Generic%202400%20Diversity%20PA.json), inspected at target-repository revision `c93edbcc6db36fd6d83f0b3f98f9bc3fe4c405b1`, uses the following GPIOs. They match the **existing** schematic; that does not qualify this adapted board for stock firmware.

| ELRS hardware key | ESP GPIO | U1003 package pin | Actual AIO net |
|---|---:|---:|---|
| serial_rx | 3 | 25 | FC_ELRS_TX |
| serial_tx | 1 | 26 | FC_ELRS_RX |
| radio_busy | 5 | 24 | ELRS_BUSY |
| radio_dio1 | 4 | 16 | ELRS_DIO |
| radio_miso | 12 | 10 | ELRS_MISO |
| radio_mosi | 13 | 12 | ELRS_MOSI |
| radio_nss | 15 | 13 | ELRS_CS |
| radio_rst | 2 | 14 | ELRS_RST |
| radio_sck | 14 | 9 | ELRS_SCK |
| ant_ctrl | 9 | 18 | ELRS_ANT_SEL |
| power_txen | 10 | 19 | ELRS_PWR_TXEN |
| button | 0 | 15 | ELRS_BOOT |
| led | 16 | 8 | ELRS_ELRS_LED |

These pin definitions alone are not a flashable target. Exact ExpressLRS release/toolchain, ESP8285 flash variant and memory size, startup/flash straps, SX1281 DC-DC mode, frontend truth table and LNA gain, telemetry calibration and region configuration still require review. Do not copy upstream PA tables as measured data for this board. No ELRS image was built, flashed or bound. Espressif's current datasheet marks ESP8285 **NRND** (revision history November 2025); sourcing and lifecycle are open risks. Replacing its MCU requires a scoped design decision, not an automatic substitution. The status LED is inherited functional receiver feedback, not a new decorative LED.

## Reproduction and observed results

Executed on Windows with KiCad CLI 10.0.8 and its Python 3.11.5. Substitute `python3` and `kicad-cli` for the absolute executables below on Linux. KiCad printed registry-access warnings locally but XML export returned exit 0. These checks ran on the issue branch against the baseline circuit, not the other lanes' later changes.

```powershell
& 'C:\Program Files\KiCad\10.0\bin\python.exe' rf/verify_reference.py
& 'C:\Program Files\KiCad\10.0\bin\python.exe' -m unittest discover -s validation -p test_rf_contract.py -v
& 'C:\Program Files\KiCad\10.0\bin\kicad-cli.exe' sch export netlist --format kicadxml -o rf/revb0-netlist-local.xml hardware/rev-b0/the1darkj-whoop-aio.kicad_sch
& 'C:\Program Files\KiCad\10.0\bin\python.exe' rf/verify_integrated.py --native-netlist rf/revb0-netlist-local.xml
```

Observed results: source provenance metadata/current connectivity check passed (upstream checkout absent); all eleven new tests passed; native XML export passed and its 58 critical endpoints agreed. The eight existing `rf/test_elrs_sheet.py` tests and seven `integrated/revb0/test_elrs_supply.py` tests also passed. Export succeeds even though whole-board ERC has open faults. The XML is a local check input, not a manufacturing output or release artifact.

The required commands were also attempted with the same Python executable:

| Command | Observed local result |
|---|---|
| `python3 validation/run_a8.py` | Exit 1: A7 host C compilation cannot start `gcc` (`FileNotFoundError`, WinError 2). This is an environment blocker, not a passing regression. |
| `python3 scripts/release_gate.py --phase integration` | Exit 0: agent policy, agent scopes, source-status hold and four-unit purchasing hold pass. |
| `python3 scripts/release_gate.py --phase production` | Exit 2, expected: `manufacturing/production-evidence.json` is absent. |

Final combined results remain the integrator/validation lane's responsibility. A passing integration gate indicates policy guardrails only. Production remains blocked.

## Remaining implementation sequence

1. Qualify the manufacturer symbols, remaining source-open ESP pads and filter pin/land-pattern mismatch; settle exact orderable MPNs and ESP flash variant. The six SE2431L NC pads are now identified, while their source symbol names still say `UNVERIFIED_PAD`; full symbol electrical types and physical land patterns remain unqualified. Then rerun whole-board native ERC without masking faults.
2. Qualify U670/L670 and supply tolerances, effective capacitors and low-cell/load-step behaviour. Keep EN physically battery-tied; characterize direct UART back-power and shared-battery faults. Preserve FC/ELRS/pilot video during AI hangs and shutdown.
3. Freeze a reviewed exact-version ELRS target from the verified GPIO crosswalk, with justified frontend/DC-DC configuration and power calibration plan; compile reproducibly and record source/toolchain/image hashes. This does not authorize flashing unreviewed hardware.
4. Coordinate 40 mm placement, supplier stack-up and 50-ohm feeds/antenna keep-outs with the PCB lane. Both receiver antenna candidates and the GNSS antenna/carrier/coax count toward total installed mass and energy. Finish routing and native parity/DRC before any fabrication candidate.
5. After independent pre-fabrication review, use first article P1-001 for supply noise/brownout, Wi-Fi/UART provisioning, binding, lost-link failsafe, RF/GNSS/VTX/ESC coexistence and power-off/back-power measurements. Units P1-002–004 remain gated on first-article results. No current work grants fabrication, purchase, flight or compliance approval.

## Primary sources

- [Pinned AnyLeaf hardware](https://github.com/AnyLeaf/elrs-hardware/tree/7302cdf9603394e0e5582ab852437479b31553e1), adapted pad snapshot in `rf/anyleaf-single-radio-padmap.tsv`; MIT attribution retained. Its original receiver is physically independent of this AIO.
- [Semtech SX1281](https://www.semtech.com/products/wireless-rf/lora-connect/sx1281): actual silicon candidate, 2.4 GHz device without ranging. Pin/value verification does not establish RF qualification.
- [Skyworks SE2431L datasheet 202410L](https://www.skyworksinc.com/-/media/skyworks/documents/products/1801-1900/se2431l_202410l.pdf), Figure 2/Table 1 and reference schematic: pads 3/4/5/7/8/17 are NC/DNC. Their existing opens match the manufacturer; no schematic topology or physical geometry was changed by this verification.
- [TI TPS63802 datasheet SLVSEU9D](https://www.ti.com/lit/ds/symlink/tps63802.pdf), Tables 7-1 and 8-3 and application/layout guidance; detailed existing screening assumptions remain in [supply007 review](../docs/REV-B0-007-ELRS-SUPPLY.md).
- [Espressif ESP8285 datasheet](https://documentation.espressif.com/0a-esp8285_datasheet_en.pdf), pin list and NRND revision history. The schematic's ESP8266-style source pin names require the exact ESP8285 package/variant review.
- [Artery AT32F435/437 reference manual Rev 2.09](https://www.arterychip.com/download/RM/RM_AT32F435_437_V2.09_EN.pdf), Tables 6-1/6-2, pp129–131: PA2 MUX7 USART2_TX and PB0 MUX6 USART2_RX. Independently corroborated by [Betaflight's pinned AT32 UART table](https://github.com/betaflight/betaflight/blob/f788303e009a5d3b5f151345db622bd756b0b7e0/src/platform/AT32/serial_uart_at32f43x.c). Neither source establishes a successful build/runtime test of this board.
- [u-blox MIA-M10Q integration manual](https://content.u-blox.com/sites/default/files/documents/MIA-M10Q_IntegrationManual_UBX-21028173.pdf), previously registered manufacturer source; the live URL could not be retrieved in this session. No new antenna-performance or current-rating claim is inferred from it.

## Historical A6 contract (superseded by the B0 status above)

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
