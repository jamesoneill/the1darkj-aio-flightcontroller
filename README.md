<div align="center">

# the1DarkJ Nuron

**AIO Whoop · 1S2P Li-ion · Rev B0 · Engineering prototype**

![Status](https://img.shields.io/badge/fabrication-blocked-b42318)
![CAD](https://img.shields.io/badge/KiCad-10.0.8-155794)
![Layout](https://img.shields.io/badge/layout-experimental-c17a11)

[KiCad project](hardware/rev-b0/) · [Firmware](firmware/) · [Test results](validation/combined-20261211/) · [Contributing](docs/SETUP-QUICKSTART.md)

</div>

## What happens when the AI freezes?

Open **Nuron Studio** and try the pilot takeover exercise. Run `python3 simulator/build.py Nuron-Studio.html` and open the resulting page locally. Select **Out and back**, **Compile & run**, then **Freeze AI**. Watch the pilot regain authority in the simulation. [Programming guide](simulator/README.md) · [Engineering evidence and decisions](docs/NURON-B0.md)

This project brings flight control, four ESCs, radio, navigation and a vision companion onto a single board for a custom indoor whoop. The design goal is to keep manual control, failsafe and pilot video available even when the companion loses power.

> [!WARNING]
> **Do not fabricate, assemble or fly this revision.** The schematic opens in KiCad, but electrical checks fail. The original repository board is a partial placement study with zero tracks. A separate 40 × 40 mm trial fits all electrical footprints. Routing, assembly fit, weight, endurance and power-off isolation remain unproven.

![Top and bottom views generated from the partial Rev B0 placement study](renders/Rev-B0-actual-CAD-partial-placement.png)

## Where to start

| Open | What it contains |
|---|---|
| [Root schematic](hardware/rev-b0/the1darkj-whoop-aio.kicad_sch) | 30 child sheets and 546 symbol instances, including 10 power flags |
| [Placement study](hardware/rev-b0/DRAFT-placement-study-NOT-FOR-FABRICATION.kicad_pcb) | 158 of 535 on-board symbols placed, 162 named nets and no routing |
| [Candidate inventory](manufacturing/b0-component-inventory-DRAFT.csv) | 503 provisional fitted entries. The inventory carries no purchasing approval. |
| [Companion power and standby](docs/AI-DECODER-STANDBY-038.md) | Decoder standby latency, missing controls and shutdown limits |
| [Import and native checks](validation/import-038/) | Source provenance, regression logs, ERC and placement DRC failures |

## V1 production readiness

**P1-001 is on hold.** The baseline 40 × 40 mm routing study contains 165 of 535 on-board sites, including 164 of 503 fitted inventory entries. The integrated power controls, the remaining placement and the motor, power, RF and signal routes are unfinished.

| Review | Result |
|---|---|
| Fabrication process | JLCPCB catalog stack JLCH06081HN1-1078 uses six layers, single-stage HDI and a 0.79 ± 0.10 mm finished thickness. U101 and U1501 have 51 lands below JLCPCB's published general 0.25 mm SMD minimum. Board-specific DFM and stack acceptance are open. [Stack and pad screen](integrated/revb0/hdi016/PROCESS.md) |
| Schematic | The schematic connects the flight gyro to the always-on FC regulator. U610 and its board feed remain absent. Native ERC reports 10 errors, down from 16. Seven supply findings depend on missing AI control drivers, one concerns the current-limited control reservoir, and two concern the grounded status pins of ideal diodes. The [land-pattern review](integrated/revb0/lands016/) reduced warnings from 41 to 17. Seven fitted sites have no local footprint. The [GNSS reserved pins](integrated/revb0/gnss067/) now have schematic connections. GNSS placement and RF filter clearance remain open. [Power paths and manufacturer guidance](integrated/revb0/rails015/README.md) |
| U1701 | TI's 1.8 V LP5907 in SOT-23-5 replaces the ST DFN. The minimum pad gap rises from 0.1195 to 0.350 mm. Its supply and shutdown transients, full-frame height and effective capacitance still need qualification. [Regulator and land review](integrated/revb0/aon013/REVIEW016.md) |
| Pilot routing | The [six-layer follow-up](hardware/routing017/routes/) joins the four DShot links, gyro, ELRS and GNSS signal paths. 571 opens remain across 219 nets. Six AI processor lands are blocked under the existing rules. |
| Miniaturisation | The [two-sided 40 mm trial](hardware/routing017/mini/) accounts for 535 references in 523 electrical footprints. It retains all 24 ESC switches. There are 1,175 opens, four U1004 clearance errors and ten ERC errors. |
| Board capacity | The [40 mm placement check](hardware/routing017/capacity/) found a minimum shortfall of 93.03 mm² even after omitting bare pads and missing geometries. The current envelope and spacing rules require a design review. |
| Routing | The gyro, three bypasses and auxiliary buck now have local copper. KiCad 10.0.8 reports 346 unconnected items, zero ordinary rule violations and 203 schematic-parity findings. Both FRONT arrows point to H1. [Current board and native checks](hardware/routing017/) |
| Parts and firmware | The camera switch has a sourced candidate footprint. The AI power-sequencing model rejects conflicting rail feedback, and the motor-disabled range diagnostic rejects repeated readings. The fitted BOM and board-specific firmware still require qualification. [Component review](manufacturing/qualification016/README.md) |

The next physical milestone is an independently reviewed board and assembly process suitable for P1-001. Pilot takeover, failsafe, pilot video with AI off, power and thermal limits, and flight performance still need first-article measurements. [First-article acceptance record](manufacturing/handoff/P1-001-first-article.md)

## Earlier reviews

**15 December 2026:** [B0.3 source recovery and fresh reproduction](docs/PROJECT-STATUS-2026-12-15.md) preserves the five follow-up PRs and the compatible historical software work. Host, simulator, ARM diagnostic and Bluejay reference checks have been rerun. The later sequencer and PCB studies remain separate engineering candidates. B0.3 fabrication approval is still blocked.


The [dated project status](docs/PROJECT-STATUS-2026-12-11.md) and [workstream plan](docs/WORKSTREAMS.md) record completed fixes, agent ownership, acceptance criteria and remaining work. [Merged PR #20](https://github.com/jamesoneill/the1darkj-aio-flightcontroller/pull/20) merged the reviewed changes into `integration`. [Fresh combined native evidence](validation/combined-20261211/README.md) records 16 schematic errors and 57 placement clearance errors; fabrication remains blocked. [PR #2](https://github.com/jamesoneill/the1darkj-aio-flightcontroller/pull/2) subsequently brought that baseline to main. The next implementation issues are [#15 through #19](https://github.com/jamesoneill/the1darkj-aio-flightcontroller/issues?q=is%3Aissue+is%3Aopen).

## Design targets

| Function | Candidate hardware |
|---|---|
| Pilot control and motors | AT32F435 with Betaflight, UART ExpressLRS and four EFM8BB51 ESC channels targeting Bluejay |
| Navigation and motion | MIA-M10Q GNSS with remote antenna, downward PMW3901 optical flow and VL53L1X ranging |
| Companion | STM32N657 with switched supplies and external memory |
| Video | One analogue FPV camera with a separate buffered tap for the TVP5150AM1 decoder |

The [host code](firmware/) exercises parts of the design. Three ARM diagnostic images and four Bluejay reference configurations reproduce their recorded hashes; these are not qualified device images. Complete physical target firmware, measurements and flight tests are outstanding.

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


## Review status

[PR 20](https://github.com/jamesoneill/the1darkj-aio-flightcontroller/pull/20) entered integration and [PR 2](https://github.com/jamesoneill/the1darkj-aio-flightcontroller/pull/2) reached main before this work. The owner controls merges to main. Studio runs entirely offline. See [the current decision log](docs/NURON-B0.md) for exact evidence and outstanding holds.
