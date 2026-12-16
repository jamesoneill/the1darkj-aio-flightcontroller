# the1DarkJ Nuron AIO Whoop · HDI escape

13 December 2026 • [Issue 16](https://github.com/jamesoneill/the1darkj-aio-flightcontroller/issues/16) • private Rev B0 engineering study. No fabrication, power or physical approval.

## Ownership and boundary

The owner selected HDI for the next routing study. Layout owns the two camera net escapes, the separate study and its rules. Power retains ownership of clock enable, boot and rail isolation. Validation compares the new copper to the private issue 15 parent at 2fee6d2d142a23f36849c6f068822e1c683ece2c. Studio opens on HDI with the prior clock case available for comparison. Existing electrical, mechanical, firmware, historical regression and release baselines stay intact. Independent review remains required.


## Decision

Use first-order 1+4+1 HDI as the active six-layer routing study on the 40 mm outline. Maintain a nominal 0.8 mm mechanical target. The [process screen](../integrated/revb0/hdi016/PROCESS.md) gives the manufacturer references and limits. None of the laser depth, pressed layer spacing, copper weights or land patterns qualify for fabrication yet. The [package check](../integrated/revb0/hdi016/LAND.md) compares the 142 physical ball positions with ST's top view. It leaves BGA mask, paste, assembly and registration open.

In the [routing study](../integrated/revb0/hdi016/ROUTING.md), four off-pad L1 to L2 microvias close the P13 camera clock and K3 disable paths without adding parts. Two local constraints apply only to the 0.7071 mm P13 lead, one for width and one for the two neighbouring pads. At nominal dimensions the latter has just 8.55 µm to spare. Keep the matching project, rules and PCB together. The conventional board is still independently reproducible.

| KiCad 10.0.8 measurement | Clock parent | HDI study |
|---|---:|---:|
| Electrical sites of 533 | 162 | 162 |
| Planar segments | 43 | 53 |
| Blind laser vias | 0 | 4 |
| Open items at equal population | 407 | 405 |
| Clearance errors | 57 | 57 |
| Copper zones | 0 | 0 |

There is no verified reference for the two inner traces or the top signals crossing them. The revised elbow clears the L2 overlap with L320.1 while leaving the front path and rear switch loop for review. Resolve the switch placement and return strategy together, then validate the full stack with the supplier before committing more high-speed routes. The local supply and ground islands still require connections. Boot timing, power-off isolation, pilot video independence and manual failsafe require separate verification. Keep the four-board fabrication gate closed.

## Reproduce

Use KiCad 10.0.8 with matching pcbnew bindings. Start at the restored repository root. The comparison script reruns native DRC for both designs plus six adverse controls in disposable copies. Its pass condition requires the existing design errors to remain visible.

```sh
python3 -B hardware/route_rev_b0_hdi.py --check
python3 -B validation/test_nuron_hdi016.py -v
d=integrated/revb0/hdi016
a=hardware/rev-b0/DRAFT-clock-route-NOT-FOR-FABRICATION.kicad_pcb
b=hardware/rev-b0/DRAFT-hdi-escape-NOT-FOR-FABRICATION.kicad_pcb
/usr/bin/python3 -B "$d/test_escape_native.py" "$a" "$b"
/usr/bin/python3 -B "$d/check_land.py" . --board "$b" --local-microvias 3
/usr/bin/python3 -B "$d/check_lasers.py" "$b"
python3 -B "$d/compare_rules.py" "$(mktemp -d)/controls"
```

The 340 fitted inventory entries without a placement preclude a conclusion about overall fit. No change to propeller clearance, measured mass, efficiency or flight time can be inferred from this study.
