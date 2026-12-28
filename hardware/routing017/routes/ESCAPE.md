# Six U1301 lands are trapped by the current rules

**The board can be placed, but six connections cannot be completed with ordinary 0.20 mm round-ended tracks, 0.20 mm clearance and off-pad vias on this footprint.** Each of the following 0.25 mm lands has four neighbours on different nets. A no-connect land still occupies copper. The nearest diagonal land may be on the same net, as R2 is for P3.

| Ball | Net | Neighbours north, east, south, west |
| --- | --- | --- |
| B2 | AI_BOOT0 | A2, B3, C2, B1 |
| B14 | N657_UART_TX | A14, B15, C14, B13 |
| C14 | CAM_D4 | B14, C15, D14, C13 |
| N14 | DEC_SDA | M14, N15, P14, N13 |
| P2 | AI_1V8_ANALOG | N2, P3, R2, P1 |
| P3 | GND | N3, P4, R3, P2 |

[Run the scan](escape.py) with the saved PCB, matching project file and custom rules in one directory.

```sh
/usr/bin/python3 -B hardware/routing017/routes/escape.py "$project"/*.kicad_pcb
```

The scan verifies the six lands are separate physical islands. It skips single-land nets and records same-net orthogonal neighbours for F2, G2, H2 and J2. P13 has a coordinate-specific exception for one 0.120 mm CAM_PCLK lead to vacant N12, with 0.160 mm clearance against N13 and P12 only. No other ball inherits it.

## Geometric proof

All dimensions below are in mm. The neighbouring centres form a diamond around each trapped land. With pitch 0.500 the diamond side is 0.707107. The land radius plus clearance is 0.325.

**Crossing a side.** Even at the midpoint, a track centre on a side can accommodate at most 0.707107 − 2 × 0.325 = **0.057107** track width. A rounded end cannot bridge the gap either. If a disc of radius r touches a side, its centre is no farther than √(0.500²/2 + r²) from the nearer endpoint. A projection beyond the segment puts it within r of an endpoint. At r = 0.100 the upper bound is 0.367424 while at least 0.425 is required. The deficit increases with r, so wider tracks and circular via lands cannot cross either.

**Changing layers inside.** Even allowing the centre of a microvia at the very edge of the trapped pad, its radial distance d from that ball must be between 0.125 and 0.500 inside the diamond. One coordinate has magnitude at least d/√2, so the nearest neighbour's squared distance is at most 0.500² + d² − √2 × 0.500 × d. This convex expression has its maximum at an interval endpoint. The distance is at most **0.420995**, below the required **0.475** for the 0.300 microvia land. Larger through vias fare worse. This already fails before drill and mask constraints.

Changing route order or increasing inner layers alone cannot fix the first escape. This bound covers the current traces and circular off-pad vias. It makes no claim about other processes or a redesigned footprint. Keep the P13 exception local. Any change requires independent review of the [HDI and assembly constraints](../../../integrated/revb0/hdi016/PROCESS.md), trace geometry, return paths and manufacturer acceptance.
