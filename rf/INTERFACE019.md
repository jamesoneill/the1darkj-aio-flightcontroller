# B0.3 receiver and GNSS interfaces for #4 and #19

Unfinished source. [Receiver replay](NURON-RX-19.md) covers the selected upstream profile. The extra interface check reads the same KiCad 10.0.8 XML, checks population flags on the startup path and rejects duplicate package pins, pin names, serial functions or nets in the flight allocation. It does not determine which pin mux the flight binary enables at runtime.

## Flight serial contract

| FC endpoint | Direction seen by FC | Other endpoint | Expected use |
| --- | --- | --- | --- |
| U101.30 PA9 USART1 AF7 | FC_ELRS_TX out | U1003.25 GPIO3 in, pad J1006 | CRSF telemetry |
| U101.31 PA10 USART1 AF7 | FC_ELRS_RX in | U1003.26 GPIO1 out, pad J1005 | CRSF control |
| U101.12 PA2 USART2 AF7 | FC_GPS_TX out | U1101.H1 in | UBX configuration |
| U101.18 PB0 USART2 AF6 | FC_GPS_RX in | U1101.G1 out | GNSS data |

See [Artery RM Tables 6-1 and 6-2](https://www.arterychip.com/download/RM/RM_AT32F435_437_V2.09_EN.pdf) and [flight allocation](../firmware/pilot015/pin-resource-allocation.csv). Use full-duplex, uninverted CRSF. No other driver may occupy either bus. [u-blox UBX-22015849 §5.3](https://content.u-blox.com/sites/default/files/documents/MIA-M10Q_DataSheet_UBX-22015849.pdf#page=18) specifies 38400 8N1, NMEA output by default, UBX and NMEA input. The 9600 safe-boot exception is separate. Verify acquisition from factory settings after a cold start and subsequent negotiated settings with actual flight firmware.

## Startup and fault review

* [Espressif ESP8285 tables 1-1 and 2-1](https://documentation.espressif.com/0a-esp8285_datasheet_en.pdf) and [boot mode guidance](https://docs.espressif.com/projects/esptool/en/latest/esp8266/advanced-topics/boot-mode-selection.html) identify the boot-sensitive pins. GPIO0 is pulled up via R1009, GPIO2 up via R1007 and GPIO15 down via R1008, each 10 kΩ. J1010 low during reset changes boot mode. GPIO2 also drives SX1281 reset and may carry serial boot traffic. GPIO15 selects the radio while low. Measure these levels through rail ramps and resets with radio loading. CHIP_EN uses R1002 and C1010 for a nominal 10 ms time constant. Neither this number nor the direct EXT_RSTB to supply connection proves reset timing.
* [Skyworks SE2431L 202410L tables 7 and 8](https://www.skyworksinc.com/-/media/SkyWorks/Documents/Products/1801-1900/SE2431L_202410L.pdf#page=6) map CSD and CPS high with CTX low to receive LNA mode. R1001 pulls CTX down with 100 kΩ. CTX high selects transmit. No firmware-controlled sleep is available on these straps. ANT_SEL low selects ANT1 and high selects ANT2. U1003 GPIO9 and GPIO10 drive selection and CTX. Neither pin has a validated power-up waveform. Verify inactive transmit during boot and resets, both antenna selections and correct loading. Do not count sleep savings.
* [u-blox UBX-21028173 §3.2.3.1](https://content.u-blox.com/sites/default/files/documents/MIA-M10Q_IntegrationManual_UBX-21028173.pdf#page=29) recommends open RESET_N in normal operation and permits a high level. U1101.C4 has a redundant external 10 kΩ R1101 pull-up to the same filtered supply as V_IO, with no capacitor or independent reset driver. Review removing it in the coordinated schematic and BOM revision. SAFEBOOT_N, V_BCKP and VIO_SEL are open. Do not assume retained configuration.
* The receiver regulator enable is on VBAT, GPS runs from FC via FB1101, and neither UART enters the AI chip directly. Direct UART nets still join independently transitioning rails. With either side off, a high output may inject via the other side's pad. Obtain rated injection limits for the selected variants. Verify depowered rail rise, input current, boot chatter rejection, RC loss and recovery under FC, receiver and AI resets before accepting independence. No electrical isolation claim follows from netlist checks.

## Outstanding supply and layout decisions

The Espressif data sheet lists ESP8285N08 (1 MB) and ESP8285H16 (2 MB) as NRND. A generic U1003 and a 1 MiB DOUT build do not establish a buyable, compatible variant. Require an exact approved order code, traceable supplier and lifecycle evidence for U1003, SX1281, SE2431L, the balun, both crystals and GNSS receiver. No substitution or order. Check package land patterns and the GPIO9/10 flash mode on the chosen silicon.

J1001 and J1008 are separate 2.4 GHz paths. J1101 is a passive external GNSS antenna path through R1102 with no active bias. Resolve exact connector, coax, radiator, orientation and keep-out geometries against the frame, battery and propeller envelope. With a supplier dielectric and copper stack, solve 50 Ω lines and check continuous returns, launch geometry and isolation from switching loops and VTX. The AnyLeaf matching values are provisional. Require calibrated port loss, return loss and antenna isolation measurements plus TX power, gain, spectral and GNSS sensitivity checks with VTX, motors, AI and telemetry individually and jointly active. The upstream PA table and LNA gain are uncalibrated on B0.3. No measured antenna mass, receive current or energy per flight is available.
