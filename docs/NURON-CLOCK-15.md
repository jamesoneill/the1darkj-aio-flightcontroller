# the1DarkJ Nuron AIO Whoop · U304 camera clock

13 December 2026 · [Issue 15](https://github.com/jamesoneill/the1darkj-aio-flightcontroller/issues/15) · private Rev B0 evaluation. Keep unpowered. No release approval.

## Coordination

Power owns the camera buffer and sequencing assumptions. The package specialist owns the candidate Nexperia land pattern. Layout owns the clock island. Integration preserves the existing 158-part pre-route regression fixture, derives an additive native routing study from it, updates the firmware input check and records independent validation. The parent is the private decoder tree 8ce6ee930375273127b1e18349762451feb3022f. The historical A5 sheet is retained verbatim.

## Electrical decision

Carry [Nexperia 74AUP1G125GW,125](https://assets.nexperia.com/documents/data-sheet/74AUP1G125.pdf) into this study with R308 at 10 kΩ. U304 remains a non-inverting, active-low enable for the decoder clock. Its original TI input transition specification is too fast for our nominal pull-up model. See the [electrical study](../integrated/revb0/clock015/CLOCK-POWER.md) for primary sources, assumptions, the failing extra-capacitance case and bank assignments. The [land study](../integrated/revb0/clock015/LAND.md) corrects the earlier package estimate. Copper is 0.75 × 0.40 mm per lead per Fig. 2 of the [SOT353-1 drawing](https://assets.nexperia.com/documents/package-information/SOT353-1.pdf). This is a provisional manufacturing input.

The 1,695 exported pin assignments are unchanged. The firmware wiring check binds the new symbol, MPN, value, footprint, C313 and both power pins. Pilot video, control and safety paths keep their prior evaluation topology. The model predicts about 1.09 mW through R308 when low at 3.3 V and around 0.54 mW through R309 at 50% duty. No measured mass, power, endurance or isolation claim is made.

## Physical result

The separate [clock board](../hardware/rev-b0/DRAFT-clock-route-NOT-FOR-FABRICATION.kicad_pcb) adds U304, R308, R309 and C313 to the same six-layer draft. Read the [layout analysis](../integrated/revb0/clock015/ROUTING.md) before editing. The decoder clock reaches the buffer. The 3.3 V and ground connections form local islands. K3 and P13 remain isolated from their networks. No new parts were added to the schematic population. No clearance, width, drill or layer concession was taken. The 48 mm variant remains independent.

Native XML supplies 96 distinct no-connect labels, including the board-format slash escape on M15. These pads have no traces. The generator preserves both U504.1 lands and verifies all 676 numbered pad occurrences. It copies exact schematic fields, including blank MPN placeholders. It preserves the original 14 pad-only part BOM disagreements pending review. Seven local reference labels move to the fabrication drawing layer to avoid new silkscreen conflicts.

KiCad 10.0.8 reported 16 ERC errors, 57 clearance errors and 407 open connections after routing. A same-placement control with only the 43 segments removed has 416 opens. The 158-component parent has 405 opens. Native schematic parity reported zero net conflicts and zero field mismatches among the placed components after projection. Counts for missing components and other warning types are capped by the checker. Use the inventory gap of 371 for planning.

## Reproduction

From the source root, use a disposable clone, Python 3.12 and KiCad 10.0.8 including its Python bindings. Native export is required to regenerate the routed board.

```sh
python3 -B hardware/assemble_rev_b0.py
python3 -B hardware/route_rev_b0_clock.py
p=integrated/revb0/clock015
base=hardware/rev-b0/DRAFT-placement-study-NOT-FOR-FABRICATION.kicad_pcb
pcb=hardware/rev-b0/DRAFT-clock-route-NOT-FOR-FABRICATION.kicad_pcb
python3 -B "$p/generate_land.py" --check
python3 -B "$p/test_clock_power.py" -v
python3 -B "$p/clock_power.py" --pinmap integrated/revb0/13-ai-n657-pinmap.csv
/usr/bin/python3 -B "$p/test_land.py" --board "$pcb"
/usr/bin/python3 -B "$p/test_route_native.py" "$base" "$pcb"
python3 -B validation/test_clock_route015.py -v
python3 -B simulator/test_clock_view.py -v
python3 -B simulator/build.py Nuron-Clock-Studio.html
```

The Board tab now contains **Clock detail**. The simulator displays local routes and unresolved endpoints. Its camera is synthetic. Follow the [target build guide](../firmware/targets/README.md) to regenerate diagnostics against the same XML. No image is cleared for installation.

## Acceptance withheld

The active-low request can remain low if the controller stalls. A functioning pull-up cannot defeat a driven-low pin. Resolve hardware inhibit on AUX loss and reset, BOOT1 bias timing, direct decoder data and control paths, source and return routing, as well as the PF3 tap bias. AI_NRST has no external supervisor in the evaluated netlist. Verify real load, skew, power sequencing and off-state leakage. Keep standby disabled. Require supported BGA fanout, actual stack-up and a complete PCB review before release. Changing the outline alone leaves the obstruction around K3 and P13 unchanged.
