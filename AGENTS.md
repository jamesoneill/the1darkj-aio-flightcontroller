# the1darkj WHOOP AIO — agent execution contract

This repository contains **unfinished engineering prototype source** (Rev A8 base). It is NOT a finished flight controller. Keep that status accurate in every document and PR.

## Non-negotiable constraints

- Hardware target: 1S Li-ion AIO, AT32F435 Betaflight FC, four EFM8BB51/Bluejay 1S ESC candidates, on-board UART ELRS, integrated GNSS receiver with externally placed antenna, one shared analogue FPV camera with separate buffered AI decode, STM32N657 AI candidate, downward PMW3901+ToF, optional front ToF, 40x40mm envelope target, black/white/gold, `the1darkj` marking, **FRONT arrow**. Four planned units P1-001–P1-004.
- Optimise **total mass and battery energy per flight**, including antennas, optics, wiring, VTX, receiver, battery, frame and motors. Avoid unverified current ratings and speculative power savings.
- No arbitrary feature expansion, no extra direction sensors, no second camera, no decorative LED, no changes to 1S Li-ion without owner-approved design note.
- Never fabricate, order, declare airworthy or create guessed Gerbers from unrouted artwork.
- Preserve working pilot control, ELRS, camera/VTX and flight MCU when AI hangs or is powered off. Manual takeover and failsafe behavior must remain independent of AI.
- Scope every task to an issue and the named feature paths. Do not modify another agent's areas without a coordination note. Cite hardware part datasheets in design decisions.
- `main` is **owner-only merge**. Agents may prepare and review PRs. Integrator may merge approved PRs to `integration` if permitted and CI is green, but must leave final `integration -> main` PR for the owner.

## Branch, review and provenance

- Baseline branch: `main` (owner-controlled). Integration branch: `integration`.
- Worker branches: `agent/<lane>/<issue-number>-<short-name>` based on latest `integration`.
- Target worker PRs to `integration`. Attach: what changed, exact test commands/output, schematic or PCB reports, source for component ratings, mass/power impact, new open risks and release-gate status. If blocked, submit a *draft* PR and specific follow-up issue. Never silently mark a gate passed.
- A PR needs automated test pass plus independent review, no unaddressed high-severity blockers for that feature, and verified source data. Passing software tests is NOT authority to build hardware.
- Conflict resolution: integrator reports contradictions and seeks an engineering choice rather than silently preferring one change.

## Specialisations

Read the individual role files in `agents/`. Work must be reproducible in CI where feasible.

| Role | Default scope |
|---|---|
| Power and AI agent | `integrated/02-*`, `integrated/06-*`, `integrated/05-*`, `optimization/`, `firmware/eco_power*` |
| RF/GNSS/ELRS agent | `integrated/11-*`, `rf/`, ELRS receive UART interface / antenna reviews |
| Flight and sensing agent | `firmware/`, `integrated/03-*`, `integrated/04-*`, Betaflight target build |
| ESC + layout agent | `esc/`, `integrated/07-*`, `mechanical/`, footprint and routing implementation |
| Independent validation agent | `validation/`, `manufacturing/`, flight/bench acceptance, CI evidence |
| PR integrator | Review/merge-to-integration (when permitted), versioning, release-gate reporting; no hardware 'sign-off' without evidence |

## Required commands

```bash
python3 validation/run_a8.py
python3 scripts/release_gate.py --phase integration
python3 scripts/release_gate.py --phase production
```

The final command is **expected to fail** until objective hardware-release evidence exists. Do not weaken it to obtain a green badge.
