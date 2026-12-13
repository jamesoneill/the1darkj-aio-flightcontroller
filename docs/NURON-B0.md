# the1DarkJ Nuron • AIO Whoop

13 December 2026 • Rev B0 • [Coordination issue 8](https://github.com/jamesoneill/the1darkj-aio-flightcontroller/issues/8)

**Nuron Studio** lets you program the advisory side of a virtual AIO Whoop. The flight controller checks each suggestion. Move a stick to reclaim control. The training model has no physical outputs.

## Try a lost companion

From the repository root run `python3 simulator/build.py Nuron-Studio.html` and open the resulting file locally. Select **Out and back**, then **Compile & run**. During assisted flight, press **Freeze AI**. Watch the last accepted suggestion age past 100 ms, then check the pilot indicator and the event log. Test radio loss separately to see the simulated FC failsafe. Press Esc for manual control. See the [programming guide](../simulator/README.md) for C, C++, Python and the bounded editor.

The [C receiver](../firmware/ai_link.c) runs in WebAssembly. JavaScript drives the fixed-step simulation and synthetic sensors. Browser and headless runs share collision geometry and the same command format. Pilot video in the exercise is a model. Simulation cannot demonstrate real electrical isolation, propeller safety, thrust or endurance.

## Engineering status

[PR 2](https://github.com/jamesoneill/the1darkj-aio-flightcontroller/pull/2) brought the baseline into main at 311aea4. The working source at integration 89fda76 had the same Git tree. The Board tab indexes the actual 40 mm draft in this repository. It shows 158 of 533 electrical placements with zero tracks. It does not claim fit. Separate experimental designs do not supersede this board.

| Area | Decision and evidence | Outstanding |
|---|---|---|
| Vehicle | Four 1102 motors with 38.1 mm propellers and one matched 1S2P Li-ion pack. Corner-forward printed composite frame remains an engineering target. | Confirm actual geometry, pack, mass, structure, thrust, energy and temperatures. |
| Studio | Procedural street and SDK developed for this project. The offline builder includes the MIT notice. Exercise the [test suite](../simulator/test.sh) and the [receiver comparison](../simulator/core/test.cjs). | The camera preview and physics are synthetic. Real timing and Windows behaviour need validation. |
| Electronics | The [baseline reports](../validation/combined-20261211/README.md) record ERC and clearance failures. | Resolve power isolation, qualify libraries, complete the routed board and pass native checks. |
| Firmware | This change only exercises desktop software. | Complete four physical target builds and independent verification before any device testing. |

Fabrication and production remain blocked. No physical change, measured efficiency gain, order or authority to fly is implied. Keep integration and owner-only main reviews separate from prototype approval.
