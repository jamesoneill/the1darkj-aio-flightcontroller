# Independent review — frame optical courtyard correction

Reviewer: actual agent `/root/b03_independent_qa`.

**PASS for the bounded geometry-study correction at `142872e27a670e40ab65b152ffd17c348c37ebb0` over `e0f8653de8083a116c923c7eea4571473e5adbde`.** No print, assembly, mechanical strength, optical qualification, power-up, manufacturing or flight approval is given.

## Exact tested boundary

The independently cloned source has tree `279cd4688cf58423e9a52c3ea3114ed5ddf219da`. The five changed paths are confined to `mechanical/corner017`: extractor, native proof, two new regression cases, README and retained author log. No PCB, circuit, part, firmware, gate or frame shape-building source changes.

The external 40 mm board has SHA-256 `5e407b676b13ed2c2079c311e97a550b450c2a0ccbde98acf18e273ae3b90575`.
Native proof is limited to KiCad 10.0.8 and the exact board; it does not extend to the 48 mm study or arbitrary future footprints.

## Fresh independent execution

- `python3 -B mechanical/corner017/test_frame.py -v`: nine tests pass.
- Old and corrected generators each ran with `--cad` against the exact locked board. Both produced one valid CadQuery 2.7.0 solid, volume 4594.4963 mm³, with five interference checks passing.
- The candidate's `check_native_optics.py` passed on the corrected output.
- My separate `independent_native_frame.py` imports neither the generator nor its checker. It reverses the reported H1 rotation to board coordinates, verifies that each reserve is a rectangle, and checks its axis limits against KiCad's actual cached courtyard bounding box and all outline vertices.
- The old report fails the independent native containment check. Every other reported geometry/model/CAD field matches. An AST comparison confirms the CAD shape-building function itself is unchanged.
- All four reported release/optical/motor/pack qualification flags remain false.

| Sensor | Corrected reserved margin | Native bounding-box margin |
| --- | ---: | ---: |
| U503 | 6.06310908 mm | 6.06957927 mm |
| U504 | 2.04025644 mm | 2.04619152 mm |

Both corrected envelopes extend 0.005 mm beyond the native courtyard bounding box in each board-coordinate direction. The full declared-stroke expansion is therefore conservative for these exact footprints and tool version. It is a geometry bound, not a physical tolerance assignment.

## Remaining limits

The complete historical frame design is still an experiment. The CAD volume is not measured printed mass. Optical fields and lens stacks, real motor and pack dimensions, wiring, fasteners, print anisotropy, strength, impact, vibration, RF effects and complete assembly fit remain unqualified. The 100 mm trial diagonal and 1.5-inch prop sweeps are study geometry, not a proven aircraft. No release or purchasing gate changes.

Evidence: `independent-native-proof.json`, `independent_native_frame.py`, `unit-tests.log`, `candidate-native-check.log`, `baseline-cad.log`, `revised-cad.log` and both generated `geometry.json` records.

