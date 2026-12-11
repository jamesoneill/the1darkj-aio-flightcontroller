# Combined engineering evidence - 11 December 2026

Tracking issue: [#8](https://github.com/jamesoneill/the1darkj-aio-flightcontroller/issues/8). **Unfinished Rev B0 prototype: fabrication, purchases, production and flight remain blocked.**

This candidate combines the independently reviewed fixes from draft PRs [#10](https://github.com/jamesoneill/the1darkj-aio-flightcontroller/pull/10), [#11](https://github.com/jamesoneill/the1darkj-aio-flightcontroller/pull/11), [#12](https://github.com/jamesoneill/the1darkj-aio-flightcontroller/pull/12), [#13](https://github.com/jamesoneill/the1darkj-aio-flightcontroller/pull/13) and [#14](https://github.com/jamesoneill/the1darkj-aio-flightcontroller/pull/14), plus the Markdown plan in [#9](https://github.com/jamesoneill/the1darkj-aio-flightcontroller/pull/9). The source has now merged into `integration` via PR #20 at `61f02db1c9a7f5ba1a9aacb782b28159f817244f`; no merge into `main` has occurred.

## Exact checked source and results

Native checks ran against local combined source `80dab4074600699485d999712f7e2da35f1a897b`; its CAD and firmware match the preceding source checkpoint `35c004e14f332d340ec941f83ae2ad8c7e004280`. Later documentation/evidence commits do not change those inputs. [summary.json](summary.json) binds the checked CAD and reports by SHA-256. Raw outputs are retained.

| Check | Fresh combined result | Evidence |
|---|---|---|
| Native schematic export | Exit 0 | [native-netlist.xml](native-netlist.xml) |
| Flight resource consistency | 49 package pins, 33 definitions, four motor timers; pass | [fc-resources.json](fc-resources.json) |
| RF/GNSS source and native connectivity | 58 critical endpoints per copy; pass | [rf-connectivity.json](rf-connectivity.json) |
| Full-severity schematic ERC | Exit 5; **16 errors, 1,083 warnings, four ignored checks** | [erc.json](erc.json), [log](erc.log) |
| Full-severity placement DRC | Exit 5; **57 clearance errors, zero courtyard overlaps, 711 warnings, 401 unconnected items, five ignored checks** | [drc.json](drc.json), [log](drc.log) |
| Full Windows validation discovery | 149 tests; seven failures and 13 errors; not a pass | [windows-discovery.log](windows-discovery.log) |
| A8 regression | Exit 1; GCC unavailable locally | [run-a8.log](run-a8.log) |
| Fabrication interlock regression | 21 tests passed | [pre-fab-tests.log](pre-fab-tests.log) |
| Integration policy | Exit 0; holds intact | [integration-gate.log](integration-gate.log) |
| Production gate | Exit 2; missing approved production manifest | [production-gate.log](production-gate.log) |
| Combined Linux CI | **PASS: 149 tests, combined A8/B0 regression, GCC sanitizer runs, 21 interlock tests and RF verification** | [linux-ci.json](linux-ci.json), [engineering run](https://github.com/jamesoneill/the1darkj-aio-flightcontroller/actions/runs/48862007169) |

The Windows discovery failures have the same seven newline comparison failures and thirteen Git-object-path/compiler errors as the unchanged Windows baseline. They are retained in full; they do not establish Linux success. The individual feature branches have passed Linux engineering, RF and fabrication-reporting jobs. The combined source subsequently passed its own Linux run at `a76d68212464682a41c03b9c527ba5bb54fb3141`; the raw Windows failures remain as historical platform evidence.

The current study contains **158 placed footprints of 533 on-board symbols, 375 unplaced, 161 named nets, zero tracks and zero vias**. It does not prove 40 x 40 mm fit or schematic/PCB parity. The new BOOT0 resistor is in the inventory but remains unplaced.

## Why the native counts differ

Baseline native ERC had 24 errors. A real BOOT0 pull resistor, datasheet-backed unused-CSI supply connections and corrected nonphysical/duplicate-output semantics remove eight errors. Fourteen undriven power inputs and two conservative LM66100 ST-to-ground conflicts remain visible. No power flags or ERC exclusions were added. The worker and independent native hosts report a stable 13-warning difference; this combined host's actual 1,083 warnings are preserved without normalizing them away.

Baseline/layout-only DRC had 400 unconnected items. Independent comparison confirms the combined count of 401: grounding two CSI pads adds two GND unrouted obligations (158 to 160); removing R7 from the analog rail reduces that rail by one (four to three). All other per-net counts are unchanged. These are real unresolved routing obligations. The only changed pad-net assignments are U1301 P8 and R7; the only moved footprint poses are TP1501 and TP1601.

The 57 remaining clearance errors are within U101, U102 and U1701 footprints under the unchanged 0.2 mm rule. No blanket rule reduction, guessed land-pattern edit or fabricated route was used. Every ignored native check remains a fabrication blocker under the hardened gate.

## Integration and review

Both lanes changed historical-preservation tests. Their nine mechanical conflicts were resolved by composing the two exact reviewed migrations: power fixtures apply only to historical expected sheets/pads, and courtyard migration applies only to the two expected testpoint coordinates. Actual current artifacts receive no normalization. All unrelated byte, net, pose, membership and no-routing assertions remain strict. Re-running both source generators produced the combined CAD/report content without an additional tracked design change.

See the [independent source and native review](../issue-007/INDEPENDENT-REVIEW.md). That review covers bounded software/source improvements and grants no electrical or airworthiness approval. Native CLI registry diagnostics were emitted on this restricted Windows host; the command outputs, actual exit codes and parseable reports remain preserved. CSV output preserves existing line-ending conventions; whitespace checking uses Git's `cr-at-eol` setting so legitimate CRLF CSV terminators are distinguished from trailing spaces.

## Remaining completion plan

1. [#15: close electrical and boot/reset contracts](https://github.com/jamesoneill/the1darkj-aio-flightcontroller/issues/15), including remaining rail drivers, decoder control and independent pilot paths.
2. [#16: qualify footprints and process stack-up](https://github.com/jamesoneill/the1darkj-aio-flightcontroller/issues/16), with exact manufacturer geometry and supplier capability.
3. [#19: qualify RF sourcing/layout/calibration](https://github.com/jamesoneill/the1darkj-aio-flightcontroller/issues/19), including ESP8285 lifecycle risk and real antenna constraints.
4. [#17: complete placement and routing](https://github.com/jamesoneill/the1darkj-aio-flightcontroller/issues/17) after reviewed electrical/part contracts, followed by fresh native parity/ERC/DRC.
5. [#18: build real board-target firmware](https://github.com/jamesoneill/the1darkj-aio-flightcontroller/issues/18) with pinned sources/toolchains and artifact hashes; host helpers are insufficient.
6. Obtain independent pre-fabrication review of the complete design; only a separately authorised first article can produce physical P1-001 evidence before P1-002-P1-004.

One provisional 0402 BOOT0 resistor was added. Exact added mass and whole-aircraft energy remain unmeasured; no endurance or energy-saving claim follows from these changes. The owner retains all merges to `main`.

Evidence provenance: narrow Git attributes preserve captured report/log bytes so downloadable artifacts match their recorded SHA-256 values. The summary separately records exact checked Windows CAD bytes and committed Git CAD bytes; any difference was verified to be line endings only. No native finding or source connection was changed by this preservation step.

Final software checkpoint: all three combined workflows completed successfully. The production-release job is skipped on integration-target PRs; the explicit local production gate remains exit 2. Successful fabrication reporting means the blocked audit was generated, not that export is permitted. Final publication updates documentation/evidence only; native CAD, firmware and gate code are unchanged from the tested source.


## Source integration completed

[PR #20](https://github.com/jamesoneill/the1darkj-aio-flightcontroller/pull/20) was merged into `integration` at `61f02db1c9a7f5ba1a9aacb782b28159f817244f` on 11 December 2026, preserving all feature and historical ancestry. Worker PRs #9–#14 are also marked merged. The exact pre-merge head `4d516462865cc31bbeae509fac603015b570e703` passed all three workflows, including 149 validation tests. Independent pre-merge review confirmed the reviewed tree and no unresolved high-severity blocker for these bounded source changes. `main` remains owner-controlled and unchanged; [owner PR #2](https://github.com/jamesoneill/the1darkj-aio-flightcontroller/pull/2) stays draft. Hardware fabrication, purchasing, production and flight remain blocked. Follow-up issues #15–#19 remain open.

This merge is engineering-source integration only. Native findings remain 16 ERC errors, 57 DRC clearance errors, 401 unconnected items, 375 unplaced symbols and zero routing. The existing evidence and detailed completion plan remain in force.
