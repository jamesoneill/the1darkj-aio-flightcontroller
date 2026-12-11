# Project status - 11 December 2026

Issue: [#8](https://github.com/jamesoneill/the1darkj-aio-flightcontroller/issues/8). Assessed baseline: `integration` at `532f879f7d58da1a831ba4c8ba548c7789764eaf`.

**Unfinished engineering prototype. Fabrication and production are blocked.** The current Rev B0 source incorporates milestone 038 and derives from the Rev A8 baseline. The source import recovered the earlier branch history; it did not establish an operational flight controller.

This document separates recorded baseline evidence from the work assigned on 11 December. The measurements and test counts below come from the committed import reports. They are not a fresh test run against the current checkout or against subsequent worker changes.

## What exists

| Area | Recorded baseline | Remaining blocker |
|---|---|---|
| Source provenance | Forty original branch tips are recorded; the import review identifies tested source `2f10992d7008e8cf670ea630fa3bbe173a9df4d4` | Each new lane must identify its own source, diff and independent review |
| Host software | Combined offline regression and 106 discovery tests passed in the import review | Host helpers are not running flight firmware or proof of hardware behaviour |
| Native schematic | KiCad 10.0.8 loaded 31 pages; export identified 470 nets and 533 component references excluding seven power flags | ERC exited 5 with 24 errors and 1,082 warnings |
| Placement study | 158 of 532 on-board symbols placed; 162 named PCB nets | 374 symbols remain unplaced; zero tracks and zero vias; full 40 x 40 mm fit unproven |
| Native placement DRC | Import report records 60 errors, 711 warnings and 400 separate unconnected items | 57 clearance faults and three courtyard overlaps, plus incomplete placement and routing |
| Land patterns | Inventory records 426 unapproved bundled footprints, 38 explicitly draft patterns, 59 missing geometries and nine missing assignments | Component/package and land-pattern qualification remain open |
| Firmware targets | Host protocol, power, sequencing, flow and planned decoder-standby helpers exist | No demonstrated Betaflight, ELRS, Bluejay or AI target binaries for this board |
| Physical units | Four planned units, P1-001 through P1-004; purchasing hold records zero produced | No board measurements, first-article acceptance or flight evidence |

Sources: [import verification and native reports](../validation/import-038/README.md), [current hardware guide](../hardware/rev-b0/README.md), [placement report](../validation/b0-placement-study.json), [firmware limitations](../firmware/README.md), [purchasing hold](../manufacturing/purchasing-hold.json) and [source manifest](../history/refs-038.txt).

The native schematic and PCB net counts describe different incomplete artifacts. They do not establish schematic/PCB parity. The DRC report is for a placement study, not a routed board.

## Engineering blockers and order of work

1. **Close pin-level and electrical contracts.** ERC reports include undriven power inputs, conflicting output types and undriven N657 BOOT0. Interface-symbol semantics must be reviewed alongside actual rail drivers; arbitrary power flags must not hide missing circuitry. Qualify receiver/RF, GNSS, regulators, ESC and BGA parts/land patterns before treating them as routable.
2. **Prove pilot-path independence in the design.** Manual control, ELRS, the flight MCU and camera/VTX must remain available when AI hangs or loses power. N657 reset/boot, supply sequencing and decoder power/control/data isolation still require verified physical implementation.
3. **Establish exact firmware resources and build inputs.** Confirm MCU package, timers/DMA, UART directions, gyro, sensors, ADC and programming paths against the source and primary documentation. Compile real target firmware where those contracts are established; retain unresolved blockers explicitly.
4. **Complete placement, routing and native verification.** Resolve candidate overlaps, place every required component, demonstrate BGA escape, optics/antenna clearances and complete electrical routing within a proven envelope. Run fresh native ERC/DRC and schematic/PCB parity checks for the completed board.
5. **Complete independent pre-fabrication review.** Verify BOM, component ratings, land patterns, manufacturing outputs, test access and target binaries. No Gerbers or assembly package should be guessed from the unrouted study.
6. **Validate the first article physically.** After separately authorised manufacture, begin with motor-off/current-limited bring-up and confirm rails, thermal behaviour, pilot video, RC/failsafe and AI-fault independence. Measured motor/RF/sensor performance and controlled flight acceptance for P1-001 precede release of the other three units.

The [decoder-standby review](AI-DECODER-STANDBY-038.md) identifies a specific unresolved shutdown budget: its optimistic separate-write standby sequence takes 925 microseconds at 400 kHz, longer than the cited modelled 855-893 microsecond hold-up scenario. This is an architectural constraint under stated assumptions, not measured board behaviour or proof that every possible shutdown design fails. Do not credit this helper as emergency load shedding or reduce reservoir mass without qualified evidence.

## Current work and boundaries

Issues [#3](https://github.com/jamesoneill/the1darkj-aio-flightcontroller/issues/3), [#4](https://github.com/jamesoneill/the1darkj-aio-flightcontroller/issues/4), [#5](https://github.com/jamesoneill/the1darkj-aio-flightcontroller/issues/5), [#6](https://github.com/jamesoneill/the1darkj-aio-flightcontroller/issues/6) and [#7](https://github.com/jamesoneill/the1darkj-aio-flightcontroller/issues/7) cover power, RF, flight, layout and validation respectively. Issue [#8](https://github.com/jamesoneill/the1darkj-aio-flightcontroller/issues/8) coordinates review and status. See [workstream assignments](WORKSTREAMS.md) and [the coordination note](COORDINATION-2026-12-11.md). These assignments are not completion claims.

Historical handoff notes describe their own snapshots. In particular, the [016 handoff](REV-B0-016-HANDOFF.md) predates the current imported source. The RF reference contract also requires reconciliation with the actual SX1281 circuit and later ELRS supply; earlier SX1280 and unimplemented-supply descriptions are not sufficient evidence of current connectivity. The purchasing hold still names A7; its explicit prohibition on orders remains active.

## Release gates and verification

The integration gate checks policy files and active fabrication/purchasing holds. Passing it does not establish electrical correctness or completeness. The production gate remains closed while the required evidence manifest and objective hardware evidence are absent. The pre-fabrication gate must also remain closed while the board is incomplete.

Required commands from the repository root:

```bash
python3 validation/run_a8.py
python3 scripts/release_gate.py --phase integration
python3 scripts/release_gate.py --phase production
```

The production command is expected to fail until objective release evidence and owner approval exist. Additional current checks and native command lines are documented in the [root guide](../README.md) and [import verification](../validation/import-038/README.md). Record actual command output and tool versions for each worker revision; historical passing logs cannot substitute for fresh evidence.

Changes proceed through scoped worker PRs to `integration`. Only the owner may merge to `main`. No merge or software test authorises manufacture or declares airworthiness. Total assembled mass, battery energy per flight, endurance and complete manufacturing cost remain unqualified; the design must include antennas, optics, wiring, VTX, receiver, battery, frame and motors in those assessments.

## Current wave results register

Implementation and review results must be appended against the exact worker and combined commits. The following fields are intentionally pending until evidence arrives. No row may be changed to PASS solely because its assignment exists.

| Issue / owner | Intended change | Commit and PR | Fresh tests and native evidence | Review / remaining blocker |
|---|---|---|---|---|
| #3 / Power/AI agent | Genuine BOOT0 pull resistor; synthetic IF1 electrical-type correction | Pending handoff | Pending; compare real ERC defects after semantic correction | Independent review pending; sequencing/isolation and other rails remain open |
| #4 / RF/GNSS agent | SX1281 and actual ELRS supply contract reconciliation | Pending handoff | Pending source/contract regression evidence | Independent review pending; RF layout/qualification/firmware remain open |
| #5 / Flight/sensing agent | Stateful advisory rejection/replay/expiry API | Pending handoff | Pending host safety tests | Independent review pending; no target build or flight-authority qualification |
| #6 / ESC/layout agent | TP1501/TP1601 placement correction | Pending handoff | Pending fresh DRC and deterministic generator evidence | Independent review pending; 57 baseline clearance faults and missing placement/routing remain open |
| #7 / Validation agent | Fail-closed native JSON report validation | Pending handoff | Pending parser regression and current check evidence | Independent review pending; successful parsing is not an ERC/DRC pass |
| #8 / Integration agent | Current status, actionable plan and coordinated boundaries | Pending final commit/review | Pending combined branch verification | Leave production/fabrication blocked and main owner-controlled |

The detailed [workstream plan](WORKSTREAMS.md) defines milestone dependencies and acceptance evidence. After lane handoffs, record exact new ERC/DRC counts separately from the baseline table above, list any test/toolchain limitations and link each PR. If results disagree, retain the contradiction and request an engineering choice rather than silently preferring a version.
