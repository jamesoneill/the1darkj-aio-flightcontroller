# Pilot signal routing check

**20 signal nets have continuous copper in the reviewed KiCad board. Power and return paths remain incomplete.** For each net, KiCad 10.0.8 `GetConnectedItems` reached every pad, segment and via from one pad. All listed traces are 0.20 mm wide. Lengths sum the planar centrelines including branches, excluding via barrels and component bodies.

| Signal | Connected pads | Length (mm) | Vias |
| --- | --- | ---: | ---: |
| DSHOT1 / E1_RX | U101.42 → R7161.1 / R7161.2 → U701.17 | 18.13 / 2.28 | 2 / 0 |
| DSHOT2 / E2_RX | U101.43 → R7261.1 / R7261.2 → U702.17 | 25.39 / 3.89 | 3 / 2 |
| DSHOT3 / E3_RX | U101.13 → R7361.1 / R7361.2 → U703.17 | 20.20 / 4.75 | 4 / 0 |
| DSHOT4 / E4_RX | U101.19 → R7461.1 / R7461.2 → U704.17 | 25.87 / 6.95 | 2 / 2 |
| SPI1_SCK | U101.15 → U102.13 | 17.35 | 2 |
| SPI1_MISO | U102.1 → U101.16 | 24.52 | 2 |
| SPI1_MOSI | U101.17 → U102.14 | 16.56 | 2 |
| GYRO_CS_N | U101.14 → U102.12, R201.2 | 35.46 | 4 |
| GYRO_INT1 | U102.4 → U101.38 | 12.42 | 2 |
| FC_ELRS_TX | U101.30 → U1003.25, J1006.1 | 46.04 | 5 |
| FC_ELRS_RX | U1003.26 → U101.31, J1005.1 | 35.08 | 4 |
| FC_GPS_TX | U101.12 → U1101.H1 | 19.49 | 3 |
| FC_GPS_RX | U1101.G1 → U101.18 | 22.06 | 2 |
| ELRS_SCK | U1003.9 → U1002.18 | 7.41 | 0 |
| ELRS_MISO | U1002.16 → U1003.10 | 9.63 | 2 |
| ELRS_MOSI | U1003.12 → U1002.17 | 10.81 | 2 |

Each DShot row separates the two nets at a nominal 100 Ω series resistor marked for population. Check receiver thresholds, edge quality, reference-plane continuity and return vias, especially on the longer branched links. This audit provides no powered or timing validation.

**Keep unpowered.** Through eight new F.Cu to In1.Cu microvia ties, J601.1 now shares the primary ground island with the flight MCU, gyro and ESC controllers. That island covers 393 of 425 GND lands. Current capacity and heat rise remain unverified. U1003.33, U1101.A9 and U1101.C9 each remain isolated. The gyro supply island does not reach U610.6. The four ESC VDD inputs, receiver and GNSS supplies remain open. The receiver still lacks ELRS_CS, ELRS_BUSY and ELRS_DIO connectivity and the RF paths are open. Optical-flow SPI2_MISO reaches U503.18 but misses R503.2. SPI2_SCK, SPI2_MOSI and PMW_CS_N remain open.
