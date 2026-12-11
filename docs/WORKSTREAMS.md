# Agent workstreams - current engineering plan

Snapshot: 11 December 2026. Coordination issue: [#8](https://github.com/jamesoneill/the1darkj-aio-flightcontroller/issues/8). Baseline: `integration` at `532f879f7d58da1a831ba4c8ba548c7789764eaf`.

The current project is **unfinished Rev B0 milestone-038 prototype source**, derived from the Rev A8 baseline. Existing circuitry and host tests are substantial, but the PCB is partial and unrouted. No working flight controller or manufactured units are established. See [the dated status and evidence](PROJECT-STATUS-2026-12-11.md) and [the coordination boundaries](COORDINATION-2026-12-11.md).

The following assignments describe work in progress. They do not claim that an issue, target build, electrical design or release gate has passed.

| Lane | Issue | Existing source and evidence | Current assignment |
|---|---|---|---|
| Power and AI | [#3](https://github.com/jamesoneill/the1darkj-aio-flightcontroller/issues/3) | Sequenced-supply candidate circuits, N657 pin mapping and host power/decoder helpers | Implement a source-backed BOOT0 pull resistor and correct synthetic IF1 electrical semantics; retain and report genuine rail/control defects |
| RF and GNSS | [#4](https://github.com/jamesoneill/the1darkj-aio-flightcontroller/issues/4) | AnyLeaf-derived SX1281 receiver circuit, separate ELRS supply and GNSS candidate | Reconcile stale reference metadata with actual source; verify receiver, UART, source and antenna constraints |
| Flight and sensing | [#5](https://github.com/jamesoneill/the1darkj-aio-flightcontroller/issues/5) | AT32 flight schematic and host advisory/flow helpers; no demonstrated target build | Implement a stateful advisory receive API that enforces rejection, replay protection and expiry; retain exact target-build/resource blockers |
| ESC and PCB | [#6](https://github.com/jamesoneill/the1darkj-aio-flightcontroller/issues/6) | Four ESC candidates and a 158-footprint placement study with no routing | Move TP1501 and TP1601 to resolve the three recorded courtyard overlaps; retain unqualified footprint clearances and full-board placement/routing blockers |
| Independent validation | [#7](https://github.com/jamesoneill/the1darkj-aio-flightcontroller/issues/7) | Offline regression, native import ERC/DRC evidence and fail-closed release gates | Implement fail-closed native JSON validation and reproduce available checks; retain actual ERC/DRC violations as failures |
| PR integration | [#8](https://github.com/jamesoneill/the1darkj-aio-flightcontroller/issues/8) | Imported history and owner-controlled integration policy | Maintain current status and scope; review lane changes, conflicts, evidence and remaining blockers before preparing PRs |

Work on a scoped `agent/<lane>/<issue-number>-<short-name>` branch from verified `integration`. Submit worker PRs to `integration`, with exact commands/results, source citations, schematic/PCB evidence when applicable, mass/power impact and unresolved risks. A blocked feature remains a draft PR with a specific follow-up issue. No agent merges to `main`.

Electrical contracts and qualified footprints must precede full routing. Target firmware work can proceed in parallel where the exact pin/resource map is established. Final native parity/ERC/DRC, reproducible target binaries and independent pre-fabrication review precede any fabrication candidate. Physical first-article validation follows only after authorised manufacture.

A code PR is reviewable when its automated checks pass, relevant source data is verified, independent review is complete, and no high-severity feature blockers remain unaddressed. A software pass does not qualify hardware.

Production requires the fully routed board, accepted native checks, sourced and qualified BOM, real Betaflight/ELRS/Bluejay/AI binaries, measured electrical/RF/thermal/motor evidence, controlled first-article flight acceptance and owner approval. P1-001 must be accepted before releasing P1-002 through P1-004. Fabrication and production remain blocked.


## Current wave: implementation and review handoff

The agent owners below refer to the assigned workstream agents. Their implementation branches remain independently reviewable. A status of IN PROGRESS means an assignment exists; it does not assert a completed code change, test result or engineering acceptance.

| Issue | Agent owner | Status | Expected review evidence | Result and PR field |
|---|---|---|---|---|
| #3 | Power/AI agent | IN PROGRESS | BOOT0 resistor net/pin proof and source citation; generator reproducibility; fresh native ERC showing both resolved and remaining defects | Pending lane handoff and independent review |
| #4 | RF/GNSS agent | IN PROGRESS | Actual SX1281/supply contract checks against the pinned AnyLeaf source, current net bindings and existing RF regression | Pending lane handoff and independent review |
| #5 | Flight/sensing agent | IN PROGRESS | Stateful receiver tests for stale frames, replay/ordering, invalid frames, timeout and pilot/failsafe rejection; explicit target-build status | Pending lane handoff and independent review |
| #6 | ESC/layout agent | IN PROGRESS | Deterministic placement diff restricted to TP1501/TP1601; fresh DRC demonstrating the courtyard result without suppressing the 57 baseline clearance faults | Pending lane handoff and independent review |
| #7 | Validation agent | IN PROGRESS | Native JSON parser tests that reject malformed, incomplete or violating reports; current commands/tool versions and unmodified release holds | Pending lane handoff and independent review |
| #8 | Integration agent | IN PROGRESS | Dated baseline and coordinated scopes; review records and exact combined branch check results | Pending final combined handoff; no main merge |

These are bounded improvements to the existing prototype. They do not complete the missing PCB routing, exact firmware targets or physical verification.

## Milestones after this wave

| Milestone | Owner and dependencies | Acceptance evidence | Current blocker |
|---|---|---|---|
| M1: trusted source and reviewable changes | All lanes; independent validation and integrator review each issue | Exact commits, changed paths, commands, source references and draft/ready PR state recorded | Lane handoffs and combined verification pending |
| M2: complete electrical and resource contracts | Power, RF, flight and ESC agents; follows relevant M1 changes | Manufacturer-backed power/reset/isolation, receiver, GNSS, ESC and exact MCU resource maps; native schematic export and accepted ERC review | Real rail/control, receiver/ESC and pin/package qualification gaps |
| M3: complete physical board | ESC/layout agent with power/RF/flight reviews; depends on M2 | Every required footprint placed and qualified, full routing, BGA escape, optical/RF clearances, schematic parity and native DRC accepted within a demonstrated envelope | Partial placement, unqualified land patterns, zero routing and unproven fit |
| M4: reproducible target firmware | Flight agent plus RF, ESC and AI specialists; depends on the relevant M2 resource/power contracts and can run alongside M3 | Pinned source/toolchains, exact Betaflight/ELRS/Bluejay/AI target builds, binary hashes and motor-free bring-up images | No demonstrated target binaries; host helpers alone are insufficient |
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
kicad-cli sch erc --exit-code-violations --format json -o /tmp/b0-erc.json hardware/rev-b0/the1darkj-whoop-aio.kicad_sch
kicad-cli pcb drc --exit-code-violations --format json -o /tmp/b0-drc.json hardware/rev-b0/DRAFT-placement-study-NOT-FOR-FABRICATION.kicad_pcb
```

Use an existing writable temporary directory for native outputs on other platforms. Do not replace committed historical reports with new results without retaining their tested revision and provenance. Baseline native reports return nonzero because violations remain; a fresh run must report its own counts and exit statuses.
