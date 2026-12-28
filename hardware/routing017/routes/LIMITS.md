# B0.3 electrical placement review

**Fabrication remains on hold.** The six-layer 40 × 40 mm board carries 523 electrical footprints, 249 on the front and 274 on the rear. These include 24 do-not-populate positions. The four Ø3 mm mounting holes are separate.

KiCad counted **1,175 open connections on the placement parent before this routing pass**. That measurement includes the inherited 255 track segments and four vias. The four U1004 gaps measure 0.175 mm against the 0.200 mm rule. See [RF review](RF.md) for the filter constraint.

Distances below are straight-line XY separations between footprint origins in the saved trial, rounded to 0.01 mm. F and B denote front and rear. Each pair shares the indicated net or function, checked on the numbered pads. These are placement diagnostics only. Actual path lengths, return loops and allowable limits require separate review.

| Circuit | Sites in matching order | Centre distances in mm |
| --- | --- | ---: |
| Flight crystal and loads | U101 F to Y101 F, Y101 F to C108 F, C109 F | 6.06, 2.66, 2.54 |
| Gyro select pull | U101 F to R201 F | 5.00 |
| ESC signal series resistors | U701 F to R7161 F, U702 F to R7261 F, U703 F to R7361 F, U704 F to R7461 F | 3.50, 3.41, 5.21, 4.03 |
| Flight switch nodes and +3V3_FC output | U610 F to L610 F, C612 F, C613 B | 4.29, 8.56, 5.04 |
| ELRS and video switch nodes | U670 B to L670 B, U620 B to L620 B | 3.04, 4.17 |
| AI main switch nodes and 3V3_AI_MAIN output | U1601 B to L1601 B, C1602 F, C1603 F | 3.04, 8.35, 8.74 |
| AI_MAIN_FB divider | U1601 B to R1601 B, R1602 B | 3.38, 5.17 |
| AI 1.8 V input and output capacitors | U1501 B to C1501 F, C1502 B, C1503 F | 4.51, 5.38, 3.36 |
| Decoder crystal and load network | U303 F to Y301 F, Y301 F to C318 F, C319 F | 10.88, 4.10, 3.51 |
| ELRS 52 MHz crystal | U1002 B to Y1002 B | 10.16 |
| ELRS_RADIO_OUT and ELRS_FRONTEND_IN | U1002 B to U1004 B, U1004 B to U1006 B | 5.49, 8.52 |
| Motor 1 phase A and B outputs | Q101 F to TP100 F, Q111 F to TP110 F | 16.07, 4.99 |
| Motor 2 phase A gate commands | U702 F to R7201 B, R7202 B | 33.05, 32.57 |
| Motor 2 phase B gate commands | U702 F to R7211 B, R7212 B | 31.78, 31.13 |
| Motor 2 phase C gate commands | U702 F to R7221 F, R7222 F | 26.58, 25.55 |
| Motor 3 gate commands and local bypass | U703 F to R7302 F, R7301 B, C7361 B | 16.63, 15.71, 7.27 |
| Phase sensing, E1_PHASE_C and E4_PHASE_B | Q121 F to R7125 F, Q411 B to R7415 B | 3.72, 17.11 |

## Rework priorities

1. Check short switch and bypass returns, gate resistors, bridges and motor exits. Each of the four converters listed above shares a face with its inductor. Moving U702 toward the lower-right edge made space for U610 and L610 but left the six motor 2 gate resistors 25.55–33.05 mm from U702. Revisit the motor 2 placement and verify the gate waveforms and return paths before accepting it. Keep divider nodes away from switch copper. Check [TPS63802 §12](https://www.ti.com/lit/ds/symlink/tps63802.pdf#page=28) and [TPS61023 §10](https://www.ti.com/lit/ds/symlink/tps61023.pdf#page=18) against the new placement.
2. Check crystal placement and loading. C318 and C319 still need load values. Bring the radio, filter, front end and matching parts together with a continuous return and an impedance-controlled route. Review antenna and switch-node coupling.
3. Verify physical access in 3D. Opposite-face courtyard projections include J601.1, J601.2 over U1002 · J1201.2, J1201.3, J1201.4 over U703 · J1201.1 over U704 · J1202.3, J1202.4 over Q121 · J1202.2 over R7121 · J1202.1 over TP192 · J1202.5 over U302. Check probe support, solder heat, wire clearance, mating connectors, cable bends, standoffs, optical fields, board flex and component heights with the actual frame and fixture.
