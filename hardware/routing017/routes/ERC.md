# Electrical checks for the 40 mm study

**Hold all four units.** I repeated KiCad 10.0.8 schematic ERC and XML export on an isolated copy of [#70](https://github.com/jamesoneill/the1darkj-aio-flightcontroller/pull/70). All 1,699 terminal assignments and pin types matched, including the 12 off-board interface pins. The native sheet reports matched exactly. ERC returned 5 with 10 errors and 11 warnings. The project still ignores single global labels, four-way junctions, simulation models and footprint filters. No rules, pin types or nets were changed.

## Ten errors

Eight supply checks represent **17 power input pins**. KiCad reports one representative per net. The first seven nets depend on missing AI control logic. Trace each passive path to its source and verify the enable, load and shutdown sequence before declaring the downstream supply driven.

| Net | Affected inputs | Path to review |
| --- | --- | --- |
| 1V8_AI_AUX | U303.20, U1301.D4 | U320 via L320 |
| 1V8_DEC_PLL | U303.4 | AUX18 via R316 |
| 1V8_DEC_ANA | U303.32 | AUX18 via R317 |
| AI_1V8_PMU_FILTERED | U1301.F1 | AUX18 via FB1301 |
| AI_1V8_ANALOG | U1301.K4, P2, R3 | AUX18 via FB1302 |
| AI_1V8_SMPS_INPUT | U1301.J1–J3 | U1501 via L1501 |
| AI_CORE | U1301.M5–M9 | Internal converter via L1301, feedback F3 |
| /25-AI-CONTROL-RESERVOIR/CTRL_DIODE_IN | U2601.1 | VBAT via R2601 and R2602 |

At 3.0 V input the two 220 Ω resistors at +1% leave at most (3.0 − 2.424074) / 444.4 = **1.296 mA** at the modeled rising threshold with zero diode drop. Bound the control supply load, startup, capacitor bias, transitions and retention before closing this finding. Review the [supply analysis](https://github.com/jamesoneill/the1darkj-aio-flightcontroller/tree/5920c2776a01873165464a4201b6b5939f7cff9d/integrated/revb0/rails015).

The other two errors are U2001.5 and U2601.5 against #FLG602.1 on GND. [TI LM66100 §5](https://www.ti.com/lit/ds/symlink/lm66100.pdf#page=3) directs unused open-drain ST to ground. Retain those connections and seek independent disposition of the raw errors.

## Eleven warnings

| Net and pin | Required review |
| --- | --- |
| GND, U1101.A5 | A4 is open and RTC_O is grounded as directed by [u-blox R08 p. 9](https://content.u-blox.com/sites/default/files/documents/MIA-M10Q_DataSheet_UBX-22015849.pdf#page=9). Review the generic bidirectional symbol. |
| GND, U102.9 | [TDK DS-000347 §§4.1, 14.3, 15.18](https://www.invensense.tdk.com/documents/inertial-sensors/datasheet-product-brief/ds-000347-icm-42688-p-datasheet.pdf#page=20) allows unused FSYNC at ground. Reset selects INT2 open drain. The [pinned driver](https://github.com/betaflight/betaflight/blob/f788303e009a5d3b5f151345db622bd756b0b7e0/src/main/drivers/accgyro/accgyro_spi_icm426xx.c#L404-L407) configures INT1 and leaves INT2 open drain. Check every firmware path for INT2 push-pull and external clock selection before use. |
| FC_LED_N U101.2, OSD_CS_N U101.25, FLASH_CS_N U101.41 | Each has one terminal. The [pilot allocation](https://github.com/jamesoneill/the1darkj-aio-flightcontroller/blob/5920c2776a01873165464a4201b6b5939f7cff9d/firmware/pilot015/pin-resource-allocation.csv) reserves pins. Confirm which peripherals are required before claiming operation. |
| ELRS_ANT_TRACE U1003.2 | The ESP Wi-Fi LNA pad lacks a validated antenna layout. The two SX1281 front-end antenna paths are separate. |
| AI_NRST U1301.C2, AI_PWR_ON_OUT U1301.D2 | Missing reset supervision and sequencer input. |
| AI_SWCLK U1301.R8, AI_SWDIO U1301.R9 | No AI debug access. J1202 belongs to the flight controller. |
| CAM_FID_OPTION U303.23 | Confirm the decoder field-ID requirement against capture firmware. |

## Sequencer decision for #3 and #15

Eight nets have only inputs and passive bias. These are AI_CHARGE_REQUEST, AI_MAIN_EN, AI_AON_EN, AI_SMPS_EN, AI_AUX_ENABLE_FROM_SEQUENCER, AI_AUX33_EN, AI_DISCHARGE_REQUEST and AI_UART_ISO_EN. AI_EN reaches only U101.20 and R104.1. Preserve default-off behaviour and independent pilot control.

Use the [inhibited sequencer](https://github.com/jamesoneill/the1darkj-aio-flightcontroller/tree/5920c2776a01873165464a4201b6b5939f7cff9d/integrated/revb0/sequence015) as a behavioural reference. Its 100 extra sites are outside this board. Its 22 distinct non-supply global signals exceed the 17 signal pins on a [Renesas SLG46826, §§2 and 5](https://www.renesas.com/en/document/dst/slg46826-datasheet?language=en#page=8). A direct single-device substitution cannot preserve that interface.

A compact implementation must retain fault memory, require fresh restart and UART-ready edges, handle supply-domain crossings and prove [ST AN5967 §3.5](https://www.st.com/resource/en/application_note/an5967-getting-started-with-hardware-development-for-stm32n6-mcus-stmicroelectronics.pdf#page=8) timing. Enable auxiliary rails after PWR_ON and actively discharge all below 0.6 V while main supplies remain valid. The [existing model](https://github.com/jamesoneill/the1darkj-aio-flightcontroller/blob/5920c2776a01873165464a4201b6b5939f7cff9d/integrated/revb0/rails015/B03.md) estimates 1,217 µs for AUX18 against 421 µs of hold-up in the 1 W case, even before detection latency. Re-evaluate with actual effective capacitances, loads, margins and cutoff thresholds.
