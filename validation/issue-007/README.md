# Issue 7 — independent validation snapshot, 11 December 2026

**Unfinished Rev B0 engineering prototype. Fabrication, orders, production and flight remain blocked.**

This issue owns `scripts/pre_fab_gate.py`, its interlock tests, current purchasing-hold metadata and this evidence directory. It changes no electrical circuit, component rating, firmware authority or release approval. Board mass and battery energy impact: none from this software/metadata change; actual mass, power and endurance remain unmeasured.

## What changed

The pre-fabrication gate previously accepted native commands from their exit status and a nonempty output file. It now parses KiCad JSON, verifies the expected v1 schema, checked source filename, KiCad version, complete error/warning/exclusion severity inclusion and mandatory report sections, and rejects errors, unconnected items, schematic parity items, excluded violations, ignored check settings and unknown severities. Both commands use `--severity-all` so excluded items cannot disappear from the report. Every ignored check blocks with no allowlist. It records report hashes and violation counts. A stale report is deleted before execution and cannot substitute for missing output. Clean reports cannot override a failed command.

Warnings remain visible for independent engineering review; a native software pass still requires complete placement/routing, exact firmware binaries and provenance, qualified BOM and an independent review of the complete design manifest before any export can occur.

Two stale required-sheet names referenced circuits that do not exist under those names. The required set now contains **all 30 actual consolidated B0 child sheets**, including the N657, UART isolation and complete implemented power/control chain, and verifies their root linkage. This removes obsolete-name diagnostics while detecting actual missing circuitry. Passing this linkage check proves file presence only.

`manufacturing/purchasing-hold.json` now identifies Rev B0 and the current date. `approved_for_orders` remains `false`; four units are planned and zero produced. The production gate is unchanged.

## Fresh results

Baseline source commit: `532f879f7d58da1a831ba4c8ba548c7789764eaf` (`integration`). Native checks used the original consolidated CAD before any other lane change. KiCad CLI 10.0.8 and its Python 3.11.5 were available on Windows. A writable `KICAD_CONFIG_HOME` was supplied. No physical hardware was tested.

| Command/check | Result | Evidence |
|---|---|---|
| Native schematic ERC | Exit 5; 24 errors, 1,082 warnings, 4 ignored checks | [baseline-erc.json](baseline-erc.json), [log](baseline-erc.log) |
| Native placement-study DRC | Exit 5; 60 errors, 711 warnings, 400 unconnected items, 5 ignored checks | [baseline-drc.json](baseline-drc.json), [log](baseline-drc.log) |
| Required A8 regression | Exit 1; GCC executable unavailable; regression did not complete | [run-a8.log](run-a8.log) |
| Full validation discovery | 106 tests; 7 failures, 13 errors on this Windows checkout | [validation-discovery.log](validation-discovery.log) |
| Pre-fab interlock tests after this change | 21 passed | [pre-fab-tests.log](pre-fab-tests.log) |
| Existing production-evidence tests | 3 passed | [release-gate-tests.log](release-gate-tests.log) |
| Integration gate | Exit 0; purchasing/source guardrails intact | [integration-gate.log](integration-gate.log) |
| Production gate | Exit 2; production-evidence manifest absent | [production-gate.log](production-gate.log) |
| Pre-fab reporting | Exit 0 for report generation; **fabrication BLOCKED**, no export requested | [pre-fab-status.json](pre-fab-status.json), [log](pre-fab.log) |

The baseline ignored ERC checks are `single_global_label`, `four_way_junction`, `simulation_model_issue` and `footprint_filter`. The DRC ignores are `missing_courtyard`, `track_not_centered_on_via`, `tuning_profile_track_geometries`, `footprint_filters_mismatch` and `footprint_type_mismatch`. They remain explicit blockers in the hardened native gate; no default is silently accepted. The full-severity rerun reports zero excluded items.

The discovery failures are retained, not reclassified as passes: seven generator byte-comparison failures follow Windows CRLF conversion; twelve historical `git show` calls pass Windows backslashes to Git object paths; one host compile cannot find `cc`. Linux CI with complete history and GCC is still required. The earlier 106-test success in `validation/import-038/` belongs to its previous Linux run, not this execution.

The pre-fab audit deliberately uses the mechanical fallback because the authoritative final electrical PCB is missing. Its `0` signal footprints describe that fallback, **not** the separately audited 158-footprint placement study. Runtime artifact paths in the pre-fab JSON identify where its own checks ran; the separate baseline native reports above are the archived native checks for this snapshot. [summary.json](summary.json) records baseline counts, native report hashes and the exact checked CAD file hashes.

## Reproduce

On a Linux checkout with full history, Python, Pillow, GCC and KiCad CLI:

```bash
python3 validation/run_a8.py
python3 -m unittest discover -s validation -v
python3 -m unittest discover -v -s validation/tests -p test_pre_fab_gate.py
python3 -m unittest discover -s validation -p test_release_gate.py -v
python3 scripts/release_gate.py --phase integration
python3 scripts/release_gate.py --phase production
kicad-cli sch erc --severity-all --exit-code-violations --format json -o /tmp/aio-erc.json hardware/rev-b0/the1darkj-whoop-aio.kicad_sch
kicad-cli pcb drc --severity-all --exit-code-violations --format json -o /tmp/aio-drc.json hardware/rev-b0/DRAFT-placement-study-NOT-FOR-FABRICATION.kicad_pcb
python3 scripts/pre_fab_gate.py --report /tmp/aio-pre-fab-status.json
```

Run each command separately so later commands do not conceal earlier exit codes. Production and native violations are expected to return nonzero until their objective blockers are resolved. The reporting command returns zero when it successfully emits a blocked audit; that is not permission to fabricate. Do not use `--export` for this source.

The captured Windows commands were equivalent invocations using `C:\Program Files\KiCad\10.0\bin\python.exe` and `kicad-cli.exe`, with outputs redirected to the linked logs. The pre-fab tests and production gate ran after the software change; baseline ERC/DRC ran on the unchanged consolidated CAD.

## Remaining work and acceptance

1. Review electrical fixes from issue 3 against manufacturer data and fresh netlist/ERC; do not suppress undriven power faults.
2. Review issue 4 RF contract against the actual receiver circuit, pin orientation and supply. Real target firmware, RF layout and measurements remain required.
3. Review issue 5 flight resource mapping and bounded host safety behavior. Require pinned native Betaflight/ELRS/ESC/N657 artifacts with hashes before interpreting target firmware as built.
4. Review issue 6 exact placement migrations and fresh DRC. Zero courtyard overlaps cannot establish complete fit or routing; all unplaced components, footprint defects and unconnected items remain blockers.
5. Run integrated Linux CI on the combined candidate, retain native error/warning details, and obtain independent design review. Preserve all unresolved high-severity findings in draft PRs.
6. Only a complete, reviewed fabrication candidate can proceed to a separately authorised first article. Validate P1-001 physically before P1-002–P1-004. No current result authorises purchasing, flight or an owner-only merge to main.

## Native report format sources

Implementation follows the [KiCad 10.0.8 CLI manual](https://docs.kicad.org/10.0/en/cli/cli.html) and [official DRC JSON v1 schema](https://schemas.kicad.org/drc.v1.json). The CLI documents `--severity-all`; the schema distinguishes included severities, excluded violations and ignored check settings. Independent review found and closed missing exclusion coverage and ignored-check handling before this handoff.

## Lossless evidence storage

The original Windows native reports and logs use CRLF line endings. Git initially normalized their committed copies, so those copies did not reproduce the captured-byte SHA256 values. The original files were retained locally and match the recorded hashes. The narrowly scoped `.gitattributes` rule `validation/issue-007/* -text` now preserves their exact bytes on commit and checkout. This correction changes no test run, report finding, gate result or recorded hash value.

Native input CAD hashes identify the precise Windows working files checked at execution; source checkout/generation line endings can differ across platforms. They are separate from native report artifact hashes. The independent-review hashes of scratch-only native artifacts remain provenance identifiers for those reviewed scratch files; they do not assert that a separate raw copy is archived in this directory.
