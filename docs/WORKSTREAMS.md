# Agent workstreams - current engineering plan

**15 December 2026:** Read [the current recovery and validation status](PROJECT-STATUS-2026-12-15.md) before the historical entries below. The independently reviewed source candidate preserves all five public follow-up PRs and the compatible B0.3 software changes. New power-circuit work stays on its own branch. Main and the fabrication gate require their separate approvals.

**13 December 2026.** Read the [current Nuron AIO Whoop decision and evidence register](NURON-B0.md) first. PR 2 has reached main. The detailed lane history below describes the earlier integration period.

Snapshot: 11 December 2026. Coordination issue: [#8](https://github.com/jamesoneill/the1darkj-aio-flightcontroller/issues/8). Baseline: `integration` at `532f879f7d58da1a831ba4c8ba548c7789764eaf`.

The current project is **unfinished Rev B0 milestone-038 prototype source**, derived from the Rev A8 baseline. Existing circuitry and host tests are substantial, but the PCB is partial and unrouted. No working flight controller or manufactured units are established. See [the dated status and evidence](PROJECT-STATUS-2026-12-11.md) and [the coordination boundaries](COORDINATION-2026-12-11.md).

The current assignments have produced bounded lane implementations and draft PRs. Combined native verification and Linux CI remain pending. The [dated results register](PROJECT-STATUS-2026-12-11.md#current-wave-results-register) records exact test counts, initial published heads and open blockers; no assignment closes an entire hardware issue.

| Lane | Issue | Existing source and evidence | Current assignment |
|---|---|---|---|
| Power and AI | [#3](https://github.com/jamesoneill/the1darkj-aio-flightcontroller/issues/3) | Sequenced-supply candidate circuits, N657 pin mapping and host power/decoder helpers | BOOT0/unused-CSI/symbol corrections implemented; 16 ERC errors remain. Reconcile combined source, then close actual power/boot/isolation blockers |
| RF and GNSS | [#4](https://github.com/jamesoneill/the1darkj-aio-flightcontroller/issues/4) | AnyLeaf-derived SX1281 receiver circuit, separate ELRS supply and GNSS candidate | SX1281/supply metadata and 58-endpoint source/native checks implemented; 11 contract tests pass. Target build and RF qualification remain open |
| Flight and sensing | [#5](https://github.com/jamesoneill/the1darkj-aio-flightcontroller/issues/5) | AT32 flight schematic and host advisory/flow helpers; no demonstrated target build | Stateful advisory API and resource checker implemented; 16 resource tests and host C/fuzz checks pass. Linux sanitizers and real target build remain open |
| ESC and PCB | [#6](https://github.com/jamesoneill/the1darkj-aio-flightcontroller/issues/6) | Four ESC candidates and a 158-footprint placement study with no routing | Both testpoints moved; six tests pass and native courtyard overlaps are zero. Qualify 57 remaining clearance errors, then complete placement/routing |
| Independent validation | [#7](https://github.com/jamesoneill/the1darkj-aio-flightcontroller/issues/7) | Offline regression, native import ERC/DRC evidence and fail-closed release gates | Native JSON gate hardened; 21 interlock tests pass and holds remain active. Record combined native/Linux results and retain unresolved defects |
| PR integration | [#8](https://github.com/jamesoneill/the1darkj-aio-flightcontroller/issues/8) | Imported history and owner-controlled integration policy | Maintain current status and scope; review lane changes, conflicts, evidence and remaining blockers before preparing PRs |

Work on a scoped `agent/<lane>/<issue-number>-<short-name>` branch from verified `integration`. Submit worker PRs to `integration`, with exact commands/results, source citations, schematic/PCB evidence when applicable, mass/power impact and unresolved risks. A blocked feature remains a draft PR with a specific follow-up issue. No agent merges to `main`.

Electrical contracts and qualified footprints must precede full routing. Target firmware work can proceed in parallel where the exact pin/resource map is established. Final native parity/ERC/DRC, reproducible target binaries and independent pre-fabrication review precede any fabrication candidate. Physical first-article validation follows only after authorised manufacture.

A code PR is reviewable when its automated checks pass, relevant source data is verified, independent review is complete, and no high-severity feature blockers remain unaddressed. A software pass does not qualify hardware.

Production requires the fully routed board, accepted native checks, sourced and qualified BOM, real Betaflight/ELRS/Bluejay/AI binaries, measured electrical/RF/thermal/motor evidence, controlled first-article flight acceptance and owner approval. P1-001 must be accepted before releasing P1-002 through P1-004. Fabrication and production remain blocked.


## Current wave: implementation and review handoff

The agent owners below refer to assigned workstream agents. Their independently reviewable lane candidates are implemented, while hardware issue closure and combined verification remain open. All published PRs are drafts to `integration`.

| Issue | Agent owner | Current status | Lane evidence | PR / next action |
|---|---|---|---|---|
| #3 | Power/AI agent | DRAFT PR; COMBINED NATIVE CHECKS PENDING | 10 N657 + 4 boundary + 4 migration tests; 16 ERC errors remain | [PR #14](https://github.com/jamesoneill/the1darkj-aio-flightcontroller/pull/14); retain 14 undriven rails and two ST conflicts |
| #4 | RF/GNSS agent | DRAFT PR; FOLLOW-UP/COMBINED CHECKS PENDING | 11 contract tests; 58 critical endpoints; 8 RF and 7 supply regressions | [PR #13](https://github.com/jamesoneill/the1darkj-aio-flightcontroller/pull/13); no RF/firmware qualification |
| #5 | Flight/sensing agent | DRAFT PR; COMBINED LINUX CHECKS PENDING | 16 resource mutations; MSVC stateful protocol tests; 100,000 fuzz mutations | [PR #10](https://github.com/jamesoneill/the1darkj-aio-flightcontroller/pull/10); no target build or motor authority |
| #6 | ESC/layout agent | DRAFT PR; COMBINED GENERATOR/NATIVE CHECKS PENDING | 6 tests; 57 DRC errors, zero courtyard overlaps; 711 warnings/400 unconnected | [PR #12](https://github.com/jamesoneill/the1darkj-aio-flightcontroller/pull/12); full board remains unplaced/unrouted |
| #7 | Validation agent | DRAFT PR; COMBINED CHECKS PENDING | 21 interlock + 3 production tests; all ignored native rules explicitly block | [PR #11](https://github.com/jamesoneill/the1darkj-aio-flightcontroller/pull/11); baseline full discovery failed locally, Linux CI required |
| #8 | Integration agent | DRAFT PR; RESULTS UPDATE/COMBINED REVIEW IN PROGRESS | Detailed plans, lane handoffs and independent focused reruns recorded | [PR #9](https://github.com/jamesoneill/the1darkj-aio-flightcontroller/pull/9); record exact final combined head and CI, no main merge |

These are bounded improvements to the existing prototype. They do not complete the missing PCB routing, exact firmware targets or physical verification.

## Milestones after this wave

| Milestone | Owner and dependencies | Acceptance evidence | Current blocker |
|---|---|---|---|
| M1: trusted source and reviewable changes | All lanes; independent validation and integrator review each issue | Exact commits, changed paths, commands, source references and draft/ready PR state recorded | All six draft PRs published; combined XML consistency passed at `35c004e`, while fresh native checks, Linux CI and final review remain pending |
| M2: complete electrical and resource contracts | Power, RF, flight and ESC agents; follows relevant M1 changes | Manufacturer-backed power/reset/isolation, receiver, GNSS, ESC and exact MCU resource maps; native schematic export and accepted ERC review | [#15 electrical/boot/decoder](https://github.com/jamesoneill/the1darkj-aio-flightcontroller/issues/15) and [#19 RF sourcing/layout](https://github.com/jamesoneill/the1darkj-aio-flightcontroller/issues/19) remain open |
| M3: complete physical board | ESC/layout agent with power/RF/flight reviews; depends on M2 | Every required footprint placed and qualified, full routing, BGA escape, optical/RF clearances, schematic parity and native DRC accepted within a demonstrated envelope | 533 on-board symbols, 158 placed/375 unplaced; [#16 qualified lands/process](https://github.com/jamesoneill/the1darkj-aio-flightcontroller/issues/16) and [#17 full placement/routing](https://github.com/jamesoneill/the1darkj-aio-flightcontroller/issues/17) remain open |
| M4: reproducible target firmware | Flight agent plus RF, ESC and AI specialists; depends on the relevant M2 resource/power contracts and can run alongside M3 | Pinned source/toolchains, exact Betaflight/ELRS/Bluejay/AI target builds, binary hashes and motor-free bring-up images | [#18 real target firmware artifacts](https://github.com/jamesoneill/the1darkj-aio-flightcontroller/issues/18) remains open; host helpers are insufficient |
| M5: independent pre-fabrication acceptance | Validation agent and owner; depends on M2-M4 | Full BOM and component/package sourcing, accepted native reports, reviewed manufacturing candidate, test access and explicit owner decision | All-board design, routing, build and review evidence incomplete |
| M6: first-article and remaining-unit acceptance | Qualified physical test/review with owner; only after separately authorised manufacture following M5 | P1-001 motor-off electrical/RF/video/failsafe/thermal evidence, controlled motor/flight acceptance, measured mass/energy and signed release evidence before P1-002-004 | No manufactured boards or physical measurements |

No milestone has an automatic completion date or permission to fabricate. Record remaining defects even when an earlier bounded software change passes.

## Verification required at handoff

From the repository root, record the tool versions and exact exit status for each relevant command. Native checks must keep genuine violations visible. Generators modify reports and CAD files: review the resulting diff and retain only scoped, intended changes.

```bash
python3 validation/run_a8.py
python3 validation/run_b0_combined.py
python3 -m unittest discover -s validation -v
python3 rf/verify_reference.py
python3 rf/test_elrs_sheet.py
python3 scripts/release_gate.py --phase integration
python3 scripts/release_gate.py --phase production
```

The production command is expected to return a blocking status. Missing tooling or a blocked command is a recorded limitation, never a passing result. Include each new feature's focused test command in its issue and PR; the integrator must append the actual command and output summary to the dated status after handoff.

Native commands, run separately:

```bash
kicad-cli sch export netlist --format kicadxml -o /tmp/b0-netlist.xml hardware/rev-b0/the1darkj-whoop-aio.kicad_sch
kicad-cli sch erc --severity-all --exit-code-violations --format json -o /tmp/b0-erc.json hardware/rev-b0/the1darkj-whoop-aio.kicad_sch
kicad-cli pcb drc --severity-all --exit-code-violations --format json -o /tmp/b0-drc.json hardware/rev-b0/DRAFT-placement-study-NOT-FOR-FABRICATION.kicad_pcb
```

Use an existing writable temporary directory for native outputs on other platforms. Do not replace committed historical reports with new results without retaining their tested revision and provenance. Baseline native reports return nonzero because violations remain; a fresh run must report its own counts and exit statuses.

## Immediate integration checklist

1. Apply each independently reviewed lane commit to the combined candidate and record exact remote PR heads; keep every PR draft while its remaining blockers are present.
2. Regenerate from the source generators. Preserve the power lane's two reviewed CSI pad-net changes and additional unplaced resistor together with the layout lane's two exact testpoint moves. Confirm inventory counts (533/158/375), 161 candidate named nets and zero tracks/vias from actual combined output; do not assume independent lane counts prove combined consistency.
3. Rerun focused feature tests, the combined Linux regression and GCC sanitizers. Preserve the Windows baseline failure record separately; a working MSVC host run does not replace sanitizer evidence.
4. Retain the successful combined XML/FC/RF consistency checkpoint at `35c004e`, then run complete-severity native ERC/DRC and repeat the XML checks if further source changes affect connectivity. Record exact checked hashes and genuine remaining errors/ignored checks; no error or default ignored rule may silently become a pass.
5. Update the dated results register with exact combined commits, CI links, native counts and unresolved risks. A software-reviewed combined candidate still requires M2-M6 evidence before physical release.


Combined checkpoint: at `35c004e`, the integrator's regeneration left committed source/board artifacts unchanged, fresh XML export succeeded, FC consistency passed 49 pins/33 resources/four motor timers and RF consistency passed 58 critical endpoints. Complete-severity combined ERC/DRC and Linux CI remain pending. Track the unfinished electrical/boot/decoder, land/process, full routing, real firmware and RF work explicitly in follow-ups #15 through #19; the dated status links each issue and its closure evidence.


## Combined software checkpoint

The reviewed fixes are collected in [merged PR #20](https://github.com/jamesoneill/the1darkj-aio-flightcontroller/pull/20). [Combined Linux CI](../validation/combined-20261211/linux-ci.json) passes 149 validation tests and the required A8/B0 host regression, with RF and fabrication-reporting workflows also successful. [Fresh combined native evidence](../validation/combined-20261211/README.md) remains blocked at 16 schematic errors, 57 clearance errors and 401 unrouted obligations. M1 has reviewable bounded code/evidence; M2-M6 remain open under the linked follow-up issues. The reviewed source is merged into integration via PR #20; owner-only main remains unchanged.


## Source integration completed

[PR #20](https://github.com/jamesoneill/the1darkj-aio-flightcontroller/pull/20) was merged into `integration` at `61f02db1c9a7f5ba1a9aacb782b28159f817244f` on 11 December 2026, preserving all feature and historical ancestry. Worker PRs #9–#14 are also marked merged. The exact pre-merge head `4d516462865cc31bbeae509fac603015b570e703` passed all three workflows, including 149 validation tests. Independent pre-merge review confirmed the reviewed tree and no unresolved high-severity blocker for these bounded source changes. [Owner PR #2](https://github.com/jamesoneill/the1darkj-aio-flightcontroller/pull/2) subsequently merged into main at 311aea4. Hardware fabrication, purchasing, production and flight remain blocked. Follow-up issues #15–#19 remain open.

This merge is engineering-source integration only. Native findings remain 16 ERC errors, 57 DRC clearance errors, 401 unconnected items, 375 unplaced symbols and zero routing. The existing evidence and detailed completion plan remain in force.
