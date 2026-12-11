<div align="center">

# the1darkj // WHOOP AIO

**1S Li-ion FPV flight controller · Rev B0 · Engineering prototype**

![Status](https://img.shields.io/badge/fabrication-blocked-b42318)
![CAD](https://img.shields.io/badge/KiCad-10.0.8-155794)
![Layout](https://img.shields.io/badge/layout-partial%20%E2%80%A2%20unrouted-c17a11)

[KiCad project](hardware/rev-b0/) · [Firmware](firmware/) · [Test results](validation/combined-20261211/) · [Contributing](docs/SETUP-QUICKSTART.md)

</div>

This project brings flight control, four ESCs, radio, navigation and a vision companion onto a single board for a custom indoor whoop. The design goal is to keep manual control, failsafe and pilot video available even when the companion loses power.

> [!WARNING]
> **Do not fabricate, assemble or fly this revision.** The schematic opens in KiCad, but electrical checks fail. The board is a partial placement study with zero routed tracks. The 40 × 40 mm fit, weight, endurance and power-off isolation remain unproven.

![Top and bottom views generated from the partial Rev B0 placement study](renders/Rev-B0-actual-CAD-partial-placement.png)

## Where to start

| Open | What it contains |
|---|---|
| [Root schematic](hardware/rev-b0/the1darkj-whoop-aio.kicad_sch) | 30 child sheets and 539 symbol instances, including five power flags |
| [Placement study](hardware/rev-b0/DRAFT-placement-study-NOT-FOR-FABRICATION.kicad_pcb) | 158 of 533 on-board symbols placed, 161 named nets and no routing |
| [Candidate inventory](manufacturing/b0-component-inventory-DRAFT.csv) | 501 provisional fitted entries. The inventory carries no purchasing approval. |
| [Companion power and standby](docs/AI-DECODER-STANDBY-038.md) | Decoder standby latency, missing controls and shutdown limits |
| [Import and native checks](validation/import-038/) | Source provenance, regression logs, ERC and placement DRC failures |

## Current plan and review candidate

The [dated project status](docs/PROJECT-STATUS-2026-12-11.md) and [workstream plan](docs/WORKSTREAMS.md) record completed fixes, agent ownership, acceptance criteria and remaining work. [Merged PR #20](https://github.com/jamesoneill/the1darkj-aio-flightcontroller/pull/20) merged the reviewed changes into `integration`. [Fresh combined native evidence](validation/combined-20261211/README.md) records 16 schematic errors and 57 placement clearance errors; fabrication remains blocked. The next implementation issues are [#15 through #19](https://github.com/jamesoneill/the1darkj-aio-flightcontroller/issues?q=is%3Aissue+is%3Aopen).

## Design targets

| Function | Candidate hardware |
|---|---|
| Pilot control and motors | AT32F435 with Betaflight, UART ExpressLRS and four EFM8BB51 ESC channels targeting Bluejay |
| Navigation and motion | MIA-M10Q GNSS with remote antenna, downward PMW3901 optical flow and VL53L1X ranging |
| Companion | STM32N657 with switched supplies and external memory |
| Video | One analogue FPV camera with a separate buffered tap for the TVP5150AM1 decoder |

The [host code](firmware/) exercises parts of the design. Target firmware builds, physical measurements and flight tests are outstanding.

## Run the engineering checks

Use a regular Git clone with history. Several regressions compare earlier board revisions by commit ID. On Linux, install Python 3.10 or newer, Pillow, DejaVu fonts and GCC with sanitizer support. Run in a clean working copy because the generators write reports and CAD files.

```bash
git clone --recurse-submodules --branch integration https://github.com/jamesoneill/the1darkj-aio-flightcontroller.git
cd the1darkj-aio-flightcontroller
python3 rf/verify_reference.py
python3 validation/run_b0_combined.py
python3 -m unittest discover -s validation -v
python3 scripts/release_gate.py --phase integration
```

The [production gate](scripts/release_gate.py) returns a blocking result until physical evidence and approvals exist. The [pre-fabrication gate](scripts/pre_fab_gate.py) also remains closed. Keep new changes on scoped branches and submit them to `integration`.

## Source and licensing

All 40 original branch tips are recorded in the [source manifest](history/refs-038.txt). Earlier revision notes describe their own snapshots. Start with [Rev B0](hardware/rev-b0/) for current work.

The [MIT licence](LICENSE) covers original project contributions. The [AnyLeaf receiver](rf/LICENSE-AnyLeaf.txt), [LibrePCB database](integrated/LICENSE-STMDB.txt) and [KiCad libraries](rev-a5-source/flight/subsection/vendor/NOTICE.md) retain their respective licences and attribution. Upstream firmware projects retain their own terms.


## Source integration completed

[PR #20](https://github.com/jamesoneill/the1darkj-aio-flightcontroller/pull/20) was merged into `integration` at `61f02db1c9a7f5ba1a9aacb782b28159f817244f` on 11 December 2026, preserving all feature and historical ancestry. Worker PRs #9–#14 are also marked merged. The exact pre-merge head `4d516462865cc31bbeae509fac603015b570e703` passed all three workflows, including 149 validation tests. Independent pre-merge review confirmed the reviewed tree and no unresolved high-severity blocker for these bounded source changes. `main` remains owner-controlled and unchanged; [owner PR #2](https://github.com/jamesoneill/the1darkj-aio-flightcontroller/pull/2) stays draft. Hardware fabrication, purchasing, production and flight remain blocked. Follow-up issues #15–#19 remain open.

This merge is engineering-source integration only. Native findings remain 16 ERC errors, 57 DRC clearance errors, 401 unconnected items, 375 unplaced symbols and zero routing. The existing evidence and detailed completion plan remain in force.
