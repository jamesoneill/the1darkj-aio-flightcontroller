# Issue 6: circular testpoint courtyard repair

**Rev B0 remains an unfinished engineering prototype. Fabrication, purchasing, assembly and flight are blocked.** This change repairs three placement-study courtyard conflicts; it does not complete the board.

Issue: https://github.com/jamesoneill/the1darkj-aio-flightcontroller/issues/6

Baseline: `532f879f7d58da1a831ba4c8ba548c7789764eaf`, the verified `integration` head on 11 December 2026.

## Finding and implemented repair

The bundled `TestPoint:TestPoint_Pad_D1.0mm` land has a 1 mm copper pad but a **2 mm circular courtyard** (`fp_circle`, radius 1 mm; 0.05 mm stroke). The old placement envelope read only courtyard lines/rectangles, then fell back to copper pad bounds. It therefore treated these testpoints as half their courtyard diameter. Native KiCad reported three overlaps: TP1601/R1601, TP1601/L1601 and TP1501/C1503.

`hardware/place_rev_b0_study.py` now applies a final circular-courtyard repair and checks every final envelope against all other same-side study parts and the existing mounting keepouts. The bounds conservatively include the courtyard stroke and retain the existing 0.15 mm packing gap. Historical packing is retained before the final repair to preserve all unrelated placements. This is a rectangle screen of the bundled geometry; native DRC remains authoritative. Unknown courtyard arc/polygon primitives fail the generator rather than silently using pad bounds. This still does not qualify assembly access or optical clearance.

| Part | Side | Previous anchor, mm | Repaired anchor, mm |
|---|---|---|---|
| TP1501 | Bottom | 106.5, 119.5 | 106.5, 120.0 |
| TP1601 | Top | 128.75, 130.25 | 128.5, 133.25 |

The **entire PCB text differs in exactly those two footprint anchor records**. Part geometry, orientation, net assignments, outline, mounting holes, marking, FRONT arrow and every other component position are preserved. No design rule, ignored check, component choice or electrical connection changes. The shared historical-test migration lists exactly these old/new coordinates and rejects stale old anchors; all other historical equality assertions remain.

## Fresh native evidence

Windows KiCad **10.0.8** and its bundled Python **3.11.5** were used. Both native reports returned **exit 5**, because violations remain. The CLI emitted harmless inability-to-create-HKCU-settings messages, then loaded the board and wrote the reports. Reports used the same installed libraries and default settings before and after.

| Native finding | Before | After |
|---|---:|---:|
| Errors in `violations` | 60 | 57 |
| Courtyard overlaps | 3 | 0 |
| Copper clearance errors | 57 | 57 |
| Warnings | 711 | 711 |
| Separate unconnected items | 400 | 400 |

The [comparison JSON](native-drc-comparison.json) records fresh timestamps, native-report hashes, complete closed-overlap descriptions and grouped remaining error descriptions. It is engineering evidence, not an approval artifact. The historical import report remains unchanged.

The remaining clearance findings are **inside individual footprints**, so moving those ICs cannot resolve them:

| Reference | Existing candidate | Findings | Native measured gaps | Required next step |
|---|---|---:|---|---|
| U101 | AT32F435CGU7 QFN48 draft/bundled land | 44 | 0.1800 mm | Qualify pad geometry against exact manufacturer package and chosen fabricator capabilities |
| U102 | ICM-42688-P bundled LGA land | 10 | 0.1500/0.1750 mm | Qualify exact recommended land geometry and manufacturing capabilities |
| U1701 | LD39020ADTPU18R explicitly draft DFN land | 3 | 0.1195 mm | Qualify manufacturer land pattern, exposed-pad treatment and fabrication process |

The enforced clearance is 0.2000 mm. It was **not reduced**. A qualified package-specific rule requires an engineering decision backed by manufacturer geometry and the actual board supplier process; blindly shrinking pads or relaxing a global rule would hide the unresolved qualification issue. No new component rating or hardware-design claim is introduced here. Source geometry is the existing bundled `rev-a5-source/flight/subsection/vendor/TestPoint.pretty/TestPoint_Pad_D1.0mm.kicad_mod`; the component inventory identifies the exact candidate footprint paths and their unapproved status.

## Reproduction and results

Run from a complete Git checkout with the historical objects retained:

```bash
python3 hardware/place_rev_b0_study.py
python3 -m unittest discover -s validation -p test_placement_courtyard006.py -v
kicad-cli pcb drc --exit-code-violations --format json -o /tmp/b0-placement-drc.json hardware/rev-b0/DRAFT-placement-study-NOT-FOR-FABRICATION.kicad_pcb
python3 validation/run_a8.py
python3 scripts/release_gate.py --phase integration
python3 scripts/release_gate.py --phase production
```

| Check run locally | Result |
|---|---|
| Placement generator | Passed: 158 footprints, 162 named nets, zero rejected placements, zero tracks |
| New regression suite | **6/6 passed**: correct circle bounds, exact two-anchor pose migration, all other placement rows preserved, repaired envelopes clear, stale migration rejected, deterministic output, blocked status retained |
| Native DRC | Exit 5, 57 errors; all three courtyard errors eliminated |
| Integration policy gate | Exit 0, purchasing hold and guardrails retained |
| Production gate | Expected exit 2, `manufacturing/production-evidence.json` absent |
| Required A8 regression | Exit 1: this Windows environment has no accessible GCC; A7 host compile stops with `[WinError 2]`. No pass claimed |
| Existing retention regression | Exit 1 in this Windows environment: historical `git show` receives backslash paths; generated CSV newline differences also affect byte comparisons. These baseline portability failures are not treated as passes; Linux engineering CI is still required |

Windows executable paths were `C:/Program Files/KiCad/10.0/bin/python.exe` and `C:/Program Files/KiCad/10.0/bin/kicad-cli.exe`. Native before/after commands used the same `pcb drc --exit-code-violations --format json` options. The new tests independently compare every actual PCB footprint pose against the baseline, allowing only the two exact anchor moves. The layout-only PCB diff additionally contains exactly those two anchor substitutions, preserving all nets and land geometry. Other workstreams may make separately reviewed schematic/pin-net changes; their connectivity tests remain authoritative. Total symbol count is checked against the current component inventory, allowing genuine schematic additions without freezing this historical count.

## Remaining plan and acceptance criteria

1. **Qualify lands and electrical source.** Resolve the remaining native schematic errors with the power/RF/flight lanes. Qualify the three clearance groups above, missing footprints and exact device packages using primary manufacturer drawings and a real supplier stackup/process. Acceptance: independently reviewed land/pin source data and resolved or technically justified native rule findings; retain every unresolved item in the hold.
2. **Complete component placement.** Only **158 of 532** on-board electrical symbols are placed; **374 remain unplaced**. Include ESC power stages, RF/GNSS keepouts, antenna/wiring/optics and BGA escape. Acceptance: full inventory coverage, actual assembly/optical clearances and independent mechanical review within the target envelope. Passing this partial packing study does not prove 40 by 40 mm fit.
3. **Route the complete board.** The study has **zero tracks and zero vias**. Route real power/signal nets with independently reviewed high-current loops, BGA fanout, RF grounds, camera isolation and return paths. Acceptance: native schematic parity and whole-board DRC, no unconnected items, documented impedance/thermal decisions. No Gerbers or drill files before that review.
4. **Build firmware and review fabrication candidate.** Compile the real Betaflight/ELRS/ESC/AI targets and resolve pin/resource conflicts alongside the schematic. Acceptance: repeatable build logs and binary hashes, independent electrical/layout/firmware review, and pre-fabrication gates that pass from actual source data.
5. **Measure P1-001 before further units.** The owner retains manufacturing authorization. First-article bring-up must test supply/brownout, AI off/hung isolation, pilot video and ELRS/failsafe, motor/thermal behaviour and sensors. P1-002 through P1-004 remain held until the required P1-001 evidence is reviewed. Production still needs objective measurements and signed owner approval.

## Mass, energy and open risks

The outline, layer assumptions, fitted footprint count, copper shapes and components are unchanged; no measured mass or energy improvement is claimed. Future routing lengths and parasitics may differ and remain unmeasured. Moving testpoints does not establish probe access, power integrity, RF compatibility, physical fit or airworthiness. The board remains a partially placed, unrouted study with unapproved footprints and no target firmware or physical-release evidence.
