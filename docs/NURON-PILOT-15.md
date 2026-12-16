# the1DarkJ Nuron AIO Whoop · pilot boost isolation

13 December 2026. Rev B0. Engineering candidate for [issue 15](https://github.com/jamesoneill/the1darkj-aio-flightcontroller/issues/15) with firmware and layout dependencies. Keep the board unpowered. No fabrication approval.

## Electrical decision

The previous XML joined U101.45 (PB8) and R105.1 to U620.2 through VIDEO_EN. A driven low could disable the boost. In a reset condition the nominal 100 kΩ pull-up and pull-down formed a divider. The archived A5 data still describes the historical connection. Regenerate the B0 assembly for the current circuit.

B0 now parks U101.45 and R105.1 on FC_VIDEO_DISABLE with the empty R623.1 pad. Only R622.2, the empty Q620.3 pad and U620.2 share VIDEO_EN. Keep Q620, R623 and R624 unpopulated. The firmware fragment reserves PB8 and the linked diagnostic configuration withholds it from the Betaflight lookup. No fitted values or placement coordinates change. The 100 kΩ pull-up is retained to avoid an unqualified substitution. There is no measured change in mass or energy.

[TI TPS61023 SLVSF14B, sections 6.5 and 7.3.2, pages 5 and 9](https://www.ti.com/lit/ds/symlink/tps61023.pdf) specifies EN above 1.2 V with adequate input voltage. At an illustrative 2.8 V input the DC sink available at that threshold is (2.8 − 1.2) / 100 kΩ = 16 µA. The old divider consumed another 12 µA there, leaving 4 µA in that model. Reliable startup requires margin above the threshold. Tolerance, EN leakage, contamination, ramp rate, battery sag, reset transients, shorts and analogue behaviour still require qualification. This estimate grants no permission to fit the pull-up or energise the board.

## Verification and remaining risk

Regenerate in a disposable checkout and compare a fresh native XML export against the reviewed input. Exactly two of 1,695 endpoints change net. Only U101.45 of the affected pads is placed on the 158-site board. Its two adjacent clearances are still 0.18 mm against the 0.20 mm minimum. KiCad 10.0.8 reported 16 ERC errors with 606 warnings, 57 placement clearance errors and 401 reported opens. The matched-filename diagnostic still found 520 parity warnings. None were waived.

The actual boost is absent from the partial PCB. Flyable firmware, camera, VTX control, video buffer supply, AI tap enable and termination, RF operation and electrical independence under faults remain unresolved. Do not use a pass on the legacy interface audit as B0 evidence.

```sh
python3 -B hardware/assemble_rev_b0.py
python3 -B hardware/place_rev_b0_study.py
python3 -B validation/test_pilot015.py -v
python3 -B validation/test_power_review003.py -v
out=$(mktemp -d)
kicad-cli sch export netlist --format kicadxml -o "$out/pilot.xml" hardware/rev-b0/the1darkj-whoop-aio.kicad_sch
sh firmware/targets/test.sh "$out/pilot.xml"
python3 -B -m unittest discover -s validation -v
```

See the [diagnostic build guide](../firmware/targets/README.md) for the source pins, build and corruption tests. Where the GCC parallel link fails inside the jobserver, repeat both builds in fresh directories with one job and retain the failed logs.
