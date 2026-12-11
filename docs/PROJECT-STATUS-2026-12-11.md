# Project status - 11 December 2026

Issue: [#8](https://github.com/jamesoneill/the1darkj-aio-flightcontroller/issues/8). Assessed baseline: `integration` at `532f879f7d58da1a831ba4c8ba548c7789764eaf`.

**Unfinished engineering prototype. Fabrication and production are blocked.** The current Rev B0 source incorporates milestone 038 and derives from the Rev A8 baseline. The source import recovered the earlier branch history; it did not establish an operational flight controller.

This document separates the historical import baseline from the implemented lane candidates on 11 December. The first table preserves the import evidence. The results register records fresh lane checks and draft PRs. Combined native verification and Linux CI are still pending; lane successes must not be presented as an integrated pass.

## Historical import baseline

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

1. **Close pin-level and electrical contracts.** The power candidate fixes BOOT0 bias, unused CSI supply treatment and synthetic symbol semantics, but retains 16 ERC errors: 14 undriven power inputs and two grounded LM66100 ST conflicts requiring documented review. Interface-symbol semantics must be reviewed alongside actual rail drivers; arbitrary power flags must not hide missing circuitry. Qualify receiver/RF, GNSS, regulators, ESC and BGA parts/land patterns before treating them as routable.
2. **Prove pilot-path independence in the design.** Manual control, ELRS, the flight MCU and camera/VTX must remain available when AI hangs or loses power. N657 reset/boot, supply sequencing and decoder power/control/data isolation still require verified physical implementation.
3. **Establish exact firmware resources and build inputs.** Confirm MCU package, timers/DMA, UART directions, gyro, sensors, ADC and programming paths against the source and primary documentation. Compile real target firmware where those contracts are established; retain unresolved blockers explicitly.
4. **Complete placement, routing and native verification.** The layout candidate removes all three recorded courtyard overlaps by moving two testpoints. Qualify the remaining footprint clearance findings, place every required component, demonstrate BGA escape, optics/antenna clearances and complete electrical routing within a proven envelope. Run fresh native ERC/DRC and schematic/PCB parity checks for the completed board.
5. **Complete independent pre-fabrication review.** Verify BOM, component ratings, land patterns, manufacturing outputs, test access and target binaries. No Gerbers or assembly package should be guessed from the unrouted study.
6. **Validate the first article physically.** After separately authorised manufacture, begin with motor-off/current-limited bring-up and confirm rails, thermal behaviour, pilot video, RC/failsafe and AI-fault independence. Measured motor/RF/sensor performance and controlled flight acceptance for P1-001 precede release of the other three units.

The [decoder-standby review](AI-DECODER-STANDBY-038.md) identifies a specific unresolved shutdown budget: its optimistic separate-write standby sequence takes 925 microseconds at 400 kHz, longer than the cited modelled 855-893 microsecond hold-up scenario. This is an architectural constraint under stated assumptions, not measured board behaviour or proof that every possible shutdown design fails. Do not credit this helper as emergency load shedding or reduce reservoir mass without qualified evidence.

## Current work and boundaries

Issues [#3](https://github.com/jamesoneill/the1darkj-aio-flightcontroller/issues/3), [#4](https://github.com/jamesoneill/the1darkj-aio-flightcontroller/issues/4), [#5](https://github.com/jamesoneill/the1darkj-aio-flightcontroller/issues/5), [#6](https://github.com/jamesoneill/the1darkj-aio-flightcontroller/issues/6) and [#7](https://github.com/jamesoneill/the1darkj-aio-flightcontroller/issues/7) cover power, RF, flight, layout and validation respectively. Issue [#8](https://github.com/jamesoneill/the1darkj-aio-flightcontroller/issues/8) coordinates review and status. See [workstream assignments](WORKSTREAMS.md) and [the coordination note](COORDINATION-2026-12-11.md). These assignments are not completion claims.

Historical handoff notes describe their own snapshots. The [016 handoff](REV-B0-016-HANDOFF.md) predates the current imported source. The RF candidate repairs the stale SX1280/reference-only contract to describe the actual SX1281 circuit and dedicated ELRS supply, with manufacturer-backed NC pad and GNSS resource references. The validation candidate updates purchasing metadata from A7 to B0 while retaining `approved_for_orders: false`, four planned units and zero produced. These are lane changes awaiting combined integration, not physical acceptance.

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

All published PRs below are **drafts targeting `integration`**. Their listed initial remote heads identify the published snapshots; independently reviewed follow-ups may advance those heads. No PR has been treated here as permission to merge, manufacture or fly. The power lane is also published as draft PR #14. The integrator reports combined source checkpoint `35c004e` before this documentation update; fresh combined ERC/DRC and Linux CI remain pending.

| Issue / agent owner | Implemented change | Published PR / source | Fresh lane evidence | Remaining blocker |
|---|---|---|---|---|
| #3 / Power/AI | R1301 BOOT0 bias; unused CSI supply grounding; equivalent SMPS pad types; passive synthetic boundary and redundant FC flag removal | [Draft PR #14](https://github.com/jamesoneill/the1darkj-aio-flightcontroller/pull/14); local source `06c8602` | 10 N657 + 4 boundary + 4 exact migration tests passed; native ERC 24 to 16 errors on the same host | 14 undriven power inputs and two ST conflicts remain; boot/recovery, sequencing and isolation unqualified |
| #4 / RF/GNSS | Actual SX1281/supply contract, CRSF/GNSS/SPI GPIO checks and six manufacturer NC/DNC pad checks | [Draft PR #13](https://github.com/jamesoneill/the1darkj-aio-flightcontroller/pull/13), initial remote `164ed3dd`; NC follow-up supplied | 11 contract tests, 8 RF006 tests and 7 supply007 tests passed; 58 critical endpoints agree in source, assembled sheets and fresh native XML | Connectivity consistency only; no native ERC pass, RF layout qualification, ELRS binary or hardware failsafe evidence |
| #5 / Flight/sensing | Stateful advisory receive/poll API enforces rejection, replay tracking, safety revocation and expiry; resource/fragment checker hardened | [Draft PR #10](https://github.com/jamesoneill/the1darkj-aio-flightcontroller/pull/10), initial remote `fb7b35d`; parsing follow-up supplied | 16 resource mutation tests; MSVC C11 protocol/stateful tests and 100,000 deterministic fuzz mutations passed | GCC sanitizer/Linux CI and actual target build remain outstanding; no motor authority or target qualification from host helpers |
| #6 / ESC/layout | TP1501/TP1601 circular courtyard repair; final envelope audit and exact historical migration | [Draft PR #12](https://github.com/jamesoneill/the1darkj-aio-flightcontroller/pull/12), initial remote `c49437fe` | 6 tests passed; native DRC 60 to 57 errors, courtyard overlaps 3 to 0; 711 warnings and 400 unconnected items remain | All 57 clearance faults remain; full placement, qualified lands, routing and fit unproven |
| #7 / Validation | Fail-closed native JSON validation, all severity coverage, disabled-check blocking, actual 30-sheet requirements and B0 purchasing metadata | [Draft PR #11](https://github.com/jamesoneill/the1darkj-aio-flightcontroller/pull/11), initial remote `e25e659` | 21 interlock and 3 production-evidence tests passed; native baseline records four ERC and five DRC ignored checks | Full local discovery failed on Windows/GCC limitations; ignored checks block release; combined Linux/native checks pending |
| #8 / Integration | Current status, actionable milestones and coordinated source boundaries | [Draft PR #9](https://github.com/jamesoneill/the1darkj-aio-flightcontroller/pull/9), initial remote `95516a6`; this results update follows | Relative links and documentation diff reviewed; independent RF 11, layout 6 and interlock 21 tests rerun successfully | Combined source conflicts, native checks, current remote heads and CI still need final recording; main remains owner-controlled |

The independent review found and closed two high-severity validation gaps before this handoff: native reports must expose excluded violations through `--severity-all`, and every ignored-check setting must block rather than silently disable checks. Layout tests now derive the total symbol count from the inventory and preserve exact reviewed pose migrations, allowing the separately reviewed power-net changes without broadly exempting historical comparisons.

## Candidate geometry and remaining electrical findings

The power candidate adds one unplaced fitted 0402 resistor, so the on-board inventory becomes **533 symbols: 158 placed and 375 unplaced**. It has **zero tracks and zero vias**. The two CSI pad-net changes remove the unused review net, leaving 161 named placement-study nets in the power candidate. These are source-derived candidate counts; the combined generator/native checks must confirm them after reconciliation with the layout candidate.

The power-only ERC comparison returns exit 5 before and after: **24 to 16 errors**, with 1,069 to 1,070 warnings under that host's library configuration. The validation baseline under its configuration records 1,082 warnings, so those warning totals must not be combined into a misleading single delta. The remaining 16 errors comprise 14 undriven power checks and two LM66100 ST-to-ground conflicts. TI's documented unused-ST grounding requirement must be independently reconciled with the exact electrical model; no finding has been suppressed.

The layout-only DRC returns exit 5 with **57 clearance errors, zero courtyard overlaps, 711 warnings and 400 unconnected items**. The clearance groups are U101 (44), U102 (10) and U1701 (3), within individual candidate footprints. Moving these ICs cannot qualify their pad geometry. The global 0.2 mm clearance was retained; any package-specific process decision needs primary package data and the actual fabricator's capabilities. The comparison does not establish routing or complete 40 x 40 mm fit.

## Detailed lane plans and follow-up acceptance

Each evidence document belongs to its lane branch and is intended to be present in the combined candidate; the associated draft PR provides its published file view before integration.

| Owner / issue | Detailed evidence and plan | Next concrete acceptance step |
|---|---|---|
| Power/AI #3 | [Power/ERC plan](ISSUE-003-POWER-ERC.md) and [ERC delta](../validation/issue-003/erc-delta.json) | Trace each remaining rail through real drivers/filters, disposition the two ST findings, qualify BOOT1/clock/flash recovery and rerun native ERC without suppressions |
| RF/GNSS #4 | [RF/GNSS plan](../rf/elrs-and-gps-integration.md) | Close receiver/filter land and pin qualification, source exact ELRS target mapping/build, establish stackup/antenna/EMI evidence and test UART back-power/failsafe physically later |
| Flight/sensing #5 | [Flight plan](../firmware/ISSUE-5-FLIGHT-PLAN.md) | Build a real pinned motor-free Betaflight target with verified gyro orientation/calibration, add sensor acquisition and independent target-level advisory/manual-handover tests |
| ESC/layout #6 | [Placement plan](../mechanical/issue-006/README.md) and [native comparison](../mechanical/issue-006/native-drc-comparison.json) | Qualify the three footprint clearance groups and every missing/draft land, place all 375 remaining candidate symbols, prove BGA/optical/RF fit, then route the complete board |
| Validation #7 | [Independent validation report](../validation/issue-007/README.md) and [summary](../validation/issue-007/summary.json) | Complete combined Linux sanitizer regression and fresh native checks; retain disabled-rule/violation details and exact checked hashes; review full design/BOM/firmware evidence |
| Integration #8 | [Milestones and commands](WORKSTREAMS.md) and [coordination](COORDINATION-2026-12-11.md) | Record final worker/combined commits, PR heads, conflicts, independent review and CI conclusions; leave fabrication/production blocked and main for the owner |

At combined source checkpoint `35c004e`, the integrator regenerated the source and board and confirmed the generated artifacts match the committed files. A fresh combined whole-root XML export succeeded. The FC checker passed 49 package pins, 33 resource definitions and four motor timer entries; the RF checker passed all 58 critical endpoints against that export. These are combined consistency checks, not an ERC pass or a target build. Complete-severity combined ERC, placement DRC and Linux CI are still pending; their exact logs and final head must be added before integration acceptance. Windows local full discovery failures (7 failures and 13 errors in the validation baseline) reflect missing GCC/cc, historical Git path separators and generated newline differences; they remain failures until the appropriate Linux CI run succeeds. Native check failures remain electrical/layout blockers regardless of software CI.

Native checks must request every severity, preserving exclusions and disabled-check metadata:

```bash
kicad-cli sch erc --severity-all --exit-code-violations --format json -o /tmp/b0-erc.json hardware/rev-b0/the1darkj-whoop-aio.kicad_sch
kicad-cli pcb drc --severity-all --exit-code-violations --format json -o /tmp/b0-drc.json hardware/rev-b0/DRAFT-placement-study-NOT-FOR-FABRICATION.kicad_pcb
python3 -m unittest discover -v -s validation/tests -p test_pre_fab_gate.py
python3 -m unittest discover -s validation -p test_release_gate.py -v
```

Use an existing writable temporary directory on non-Linux hosts. The pre-fabrication reporting command may return zero because it successfully writes a blocked report; that is not an export pass. Do not request `--export` for this source. No hardware test, manufacturing file approval, purchase or main merge has occurred through these lane results.


## Tracked follow-up issues

These issues track the remaining engineering work beyond the bounded lane fixes. They remain open until their own acceptance evidence is reviewed.

| Follow-up | Owner / dependency | Closure evidence |
|---|---|---|
| [#15: remaining electrical, boot and decoder contracts](https://github.com/jamesoneill/the1darkj-aio-flightcontroller/issues/15) | Power/AI with flight and independent electrical review; precedes full routing and target bring-up | Real rail drivers and sequencing, BOOT1/recovery, decoder control/isolation, complete shutdown budget and documented disposition of all remaining native schematic findings |
| [#16: qualified footprints and process/stackup](https://github.com/jamesoneill/the1darkj-aio-flightcontroller/issues/16) | ESC/layout with power/RF/package review; precedes #17 | Primary package/land data, all missing/draft land resolutions and supplier-backed stackup, clearance, BGA and controlled-impedance process decisions |
| [#17: complete placement and routing](https://github.com/jamesoneill/the1darkj-aio-flightcontroller/issues/17) | ESC/layout; depends on #15, #16 and RF constraints from #19 | Full inventory placement/assembly/optical clearance and qualified fit, complete copper routing, native schematic parity/DRC with no unconnected items and independent review |
| [#18: real target firmware artifacts](https://github.com/jamesoneill/the1darkj-aio-flightcontroller/issues/18) | Flight/AI/ESC/RF firmware specialists; depends on the relevant electrical/resource contracts | Pinned Betaflight, ELRS, Bluejay and N657 build inputs/toolchains, exact target binaries and hashes, motor-free bring-up and target-level safety/acquisition tests |
| [#19: RF sourcing, layout and calibration](https://github.com/jamesoneill/the1darkj-aio-flightcontroller/issues/19) | RF/GNSS; coordinates with #16, #17 and #18 | Qualified exact parts and RF lands, stackup-backed matching/antenna implementation, target configuration, then measured receiver/GNSS/EMI/failsafe/calibration evidence on authorised hardware |

Passing combined software checks can advance the review of current draft PRs. It cannot close these follow-ups, grant fabrication permission or substitute for P1-001 physical acceptance.

## Fresh combined native checkpoint

The [combined evidence and completion plan](../validation/combined-20261211/README.md) supersedes earlier pending native fields for the combined candidate. Fresh full-severity ERC has **16 errors / 1,083 warnings / four ignored checks**. Placement DRC has **57 clearance errors / zero courtyard overlaps / 711 warnings / 401 unconnected items / five ignored checks**. The extra unrouted item versus the layout-only 400 is traced to the intended CSI supply-to-ground changes; it remains a routing blocker.

Fresh combined native XML passes the 49-pin / 33-definition / four-timer flight check and 58-endpoint RF check. Twenty-one fabrication-interlock tests pass; integration policy exits 0 and production exits 2. Local Windows discovery runs 149 tests but retains seven baseline newline failures and thirteen baseline Git-path/compiler errors. Combined Linux CI is pending publication; no hardware gate is passed by those software results.


## Final software checkpoint for this wave

[Combined merged PR #20](https://github.com/jamesoneill/the1darkj-aio-flightcontroller/pull/20) now passes Linux engineering CI: **149 validation tests**, the combined A8/B0 regression with GCC sanitizers, 21 fabrication-interlock tests and RF reference verification. [Exact run links and tested commit](../validation/combined-20261211/linux-ci.json) supersede earlier pending CI fields. The final publication changes Markdown/evidence only.

The source remains an unfinished prototype: **16 ERC errors, 57 DRC clearance errors, 401 unconnected items, 375 unplaced symbols and zero routing**. Follow-up issues #15-#19 are open. The reviewed source has merged into integration via PR #20; main remains unchanged and no parts have been ordered, and production/fabrication holds remain active.


## Source integration completed

[PR #20](https://github.com/jamesoneill/the1darkj-aio-flightcontroller/pull/20) was merged into `integration` at `61f02db1c9a7f5ba1a9aacb782b28159f817244f` on 11 December 2026, preserving all feature and historical ancestry. Worker PRs #9–#14 are also marked merged. The exact pre-merge head `4d516462865cc31bbeae509fac603015b570e703` passed all three workflows, including 149 validation tests. Independent pre-merge review confirmed the reviewed tree and no unresolved high-severity blocker for these bounded source changes. `main` remains owner-controlled and unchanged; [owner PR #2](https://github.com/jamesoneill/the1darkj-aio-flightcontroller/pull/2) stays draft. Hardware fabrication, purchasing, production and flight remain blocked. Follow-up issues #15–#19 remain open.

This merge is engineering-source integration only. Native findings remain 16 ERC errors, 57 DRC clearance errors, 401 unconnected items, 375 unplaced symbols and zero routing. The existing evidence and detailed completion plan remain in force.
