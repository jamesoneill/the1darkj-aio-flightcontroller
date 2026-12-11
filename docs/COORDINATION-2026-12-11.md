# Coordination note - 11 December 2026

Tracking issue: [#8](https://github.com/jamesoneill/the1darkj-aio-flightcontroller/issues/8). All lanes start from verified `integration` commit `532f879f7d58da1a831ba4c8ba548c7789764eaf` in isolated worktrees. The original checkout and other lanes remain outside each worker's edit scope.

This note records coordination for source paths that extend beyond the historical role descriptions. It does not grant electrical approval or change the fixed 1S, single-camera, sensor and pilot-control requirements in [AGENTS.md](../AGENTS.md).

| Issue | Lane | Coordinated feature paths |
|---|---|---|
| [#3](https://github.com/jamesoneill/the1darkj-aio-flightcontroller/issues/3) | Power and AI | Power/camera/N657 source under `integrated/`, associated power helpers and issue-specific evidence; any shared generator changes require integrator coordination |
| [#4](https://github.com/jamesoneill/the1darkj-aio-flightcontroller/issues/4) | RF and GNSS | `rf/`, `integrated/11-*`, receiver reference/UART review and issue-specific evidence |
| [#5](https://github.com/jamesoneill/the1darkj-aio-flightcontroller/issues/5) | Flight and sensing | Flight/advisory/sensor files under `firmware/`, `integrated/03-*`, `integrated/04-*`; coordinate any `eco_power*` changes with power lane |
| [#6](https://github.com/jamesoneill/the1darkj-aio-flightcontroller/issues/6) | ESC and PCB | `esc/`, `mechanical/`, `integrated/07-*`, land-pattern review and `hardware/place_rev_b0_study.py`; shared inventory/schema changes require coordination |
| [#7](https://github.com/jamesoneill/the1darkj-aio-flightcontroller/issues/7) | Independent validation | `validation/`, `manufacturing/`, CI and release-gate checks; review source changes independently rather than treating fixtures as hardware evidence |
| [#8](https://github.com/jamesoneill/the1darkj-aio-flightcontroller/issues/8) | Integration | `docs/WORKSTREAMS.md`, `docs/PROJECT-STATUS-2026-12-11.md`, this coordination note and integration/review reporting |

Consolidated files under `hardware/rev-b0/sheets/` are generated. Change the source generator or source sheet and regenerate reproducibly. Workers must list generated changes and avoid silently accepting unrelated regenerated output. The integrator must reconcile competing changes to shared generators and report engineering contradictions rather than selecting a design silently.

Each worker records exact changed paths, commands, exit statuses, source references, open defects, mass/power implications and release-gate state. Independent review and green relevant checks are prerequisites to any permitted feature merge into `integration`. Keep blocked work in draft with a specific follow-up issue. The owner retains final `main` authority; no auto-merge to `main`, fabrication, orders or production acceptance is authorised here.

Current wave cross-scope agreement: the power lane may correct synthetic IF1 electrical pin semantics in shared source generators/sheets while preserving every net binding. This is coordinated with the flight/sensing and ESC/layout scopes under #8; regenerated output must be identified explicitly and independently reviewed. Such a correction may expose genuine undriven power nets and must not be replaced with blanket power flags or report exclusions. The layout lane's current placement correction is limited to TP1501 and TP1601; other footprint, routing and schematic work remains separately reviewable.


Handoff update: draft PRs #9 (documentation), #10 (flight), #11 (validation), #12 (layout), #13 (RF) and #14 (power) target `integration`. Review-driven follow-ups remain part of their own lanes. The combined candidate must preserve both the explicit power sheet/pad migrations and the explicit two-testpoint coordinate migrations. Historical fixtures may adapt only those reviewed expectations; no whole-sheet or net-coverage exemption is authorised. Native checks now request `--severity-all`; excluded violations and every ignored rule remain visible blockers. The independent reviewer reran RF 11, layout 6 and validation interlock 21 tests successfully; those focused results do not establish combined CI or hardware acceptance.


Follow-up scope is tracked by issues #15 (electrical/boot/decoder), #16 (qualified lands/process/stackup), #17 (complete placement/routing), #18 (real target firmware) and #19 (RF sourcing/layout/calibration). Their links, dependencies and closure evidence are in the dated status and milestone table. Combined source checkpoint `35c004e` has a clean regeneration and successful XML/FC/RF consistency checks; fresh combined ERC/DRC and Linux CI are not yet recorded as passing.

Final combined test composition: power migration is applied only to historical expected sheet bytes and P8/R7 pad maps; courtyard migration is independently applied only to TP1501/TP1601 expected positions. Nine test-file conflicts were composed without selecting a competing circuit or removing unrelated assertions. The current source and board are checked as generated. Fresh combined native evidence, exact source/report hashes and unresolved 401 routing items are in `validation/combined-20261211/` under #8 coordination.
