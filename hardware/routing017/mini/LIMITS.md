# B0.3 electrical placement review

**Hold for re-placement.** The 40 mm trial carries all 523 electrical sites. KiCad connectivity still reports 1,175 opens. U1004 has four 0.175 mm pad gaps against the unchanged 0.200 mm rule. Resolve the filter land or part choice before routing.

Distances below are straight-line XY separations between footprint origins in the saved trial, rounded to 0.01 mm. F and B denote front and rear. Each pair shares the indicated net or function, checked on the numbered pads. These are placement diagnostics only. Actual path lengths, return loops and allowable limits require separate review.

| Circuit | Sites in matching order | Centre distances in mm |
| --- | --- | ---: |
| Flight switch nodes and +3V3_FC output | U610 B to L610 F, C612 B, C613 F | 6.43, 16.86, 9.34 |
| ELRS and video switch nodes | U670 F to L670 B, U620 B to L620 B | 12.00, 10.77 |
| AI main switch nodes and 3V3_AI_MAIN output | U1601 B to L1601 B, C1602 F, C1603 B | 16.51, 4.59, 6.26 |
| AI_MAIN_FB divider | U1601 B to R1601 B, R1602 B | 24.36, 25.09 |
| AI 1.8 V input and output capacitors | U1501 B to C1501 F, C1502 F, C1503 B | 3.36, 4.51, 5.34 |
| Decoder crystal and load network | U303 F to Y301 B, Y301 B to C318 B, C319 B | 25.44, 26.39, 29.65 |
| ELRS 52 MHz crystal | U1002 B to Y1002 B | 10.04 |
| ELRS_RADIO_OUT and ELRS_FRONTEND_IN | U1002 B to U1004 B, U1004 B to U1006 B | 10.26, 11.05 |
| Motor 1 phase A and B outputs | Q101 B to TP100 F, Q111 F to TP110 F | 8.64, 8.14 |
| Motor 3 gate commands and local bypass | U703 F to R7302 F, R7301 B, C7361 F | 20.23, 22.97, 3.73 |
| Phase sensing, E1_PHASE_C and E4_PHASE_B | Q121 F to R7125 B, Q411 B to R7415 B | 8.89, 17.12 |

## Rework priorities

1. Group the flight and ESC supply loops, gate resistors, bridges and motor exits first. Keep divider nodes away from switch copper. Check [TPS63802 §12](https://www.ti.com/lit/ds/symlink/tps63802.pdf#page=28) and [TPS61023 §10](https://www.ti.com/lit/ds/symlink/tps61023.pdf#page=18) against the new placement.
2. Check crystal placement and loading. C318 and C319 still need load values. Bring the radio, filter, front end and matching parts together with a continuous return and an impedance-controlled route. Review antenna and switch-node coupling.
3. Verify physical access in 3D. Opposite-face courtyard projections include J601.1, J601.2 over U1002 · J1201.1, J1201.2, J1201.3, J1201.4 over C3001 · J1202.1 over Q121 · J1202.4 over TP110 · J1202.2, J1202.3 over TP120. Check probe support, solder heat, wire clearance, mating connectors, cable bends, standoffs, optical fields, board flex and component heights with the actual frame and fixture.
