# Rev B0 — consolidated engineering draft (016)
**NOT FOR FABRICATION.** Open `the1darkj-whoop-aio.kicad_pro` and its root schematic in KiCad. The 15 child sheets are generated from the existing `integrated/` sources; edit those sources and regenerate, rather than editing the generated copies and losing changes. `DRAFT-placement-study-NOT-FOR-FABRICATION.kicad_pcb` is a separate, incomplete net-bearing study, not the authoritative release PCB. Do not rename it to the final PCB to bypass the gate.

Reproduce from repository root:

```sh
python3 validation/run_b0_combined.py
python3 hardware/render_rev_b0_study.py
python3 scripts/pre_fab_gate.py --report /tmp/b0-pre-fab.json
```

The PCB study uses actual bundled candidate footprints, 51 electrical instances (including 12 motor phase solder pads), 122 named nets taken from uniquely mapped schematic pins and four mechanical holes. No segments or vias. Rectangle/courtyard fit screening is not native DRC. Remaining 383 on-board symbols have no placement in this study. Final component heights, optical orientation/clearances, antenna areas, power-loop placement, copper routing and stackup have not been validated. Front-arrow/branding/silk positions need native clearance review. Bottom footprints use mirrored draft geometry, not a checked assembly model. No accurate 3D models for this assembly have been verified.

The BOM is provisionally frozen. `manufacturing/b0-component-inventory-DRAFT.csv` includes all 442 schematic instances, of which 434 are on-board and 402 are fitted BOM entries; it is not an orderable supplier BOM. 347 on-board entries have bundled but unapproved geometry, 59 lack bundled geometry, 18 have no footprint and 10 have explicitly draft land patterns. The new 7 decouplers and 1uH inductor value change address identified missing electrical requirements, not scope expansion. No approved part substitution or order was made. Some bundled land patterns are themselves engineering proposals; presence never implies qualification.

Source reference: ST AN5967 (https://www.st.com/resource/en/application_note/an5967-getting-started-with-hardware-development-for-stm32n6-mcus-stmicroelectronics.pdf). The rendered source visibly identifies Rev 4 Dec 2025, Table 4, while extracted text identifies Rev 7 Nov 2026. Do not approve the complete sequencing requirements until the controlled revision is reconciled. Input decoupling and 1uH nominal are based on the rendered table. High-current VDDSMPS connects directly to the candidate auxiliary supply, filtered PMU branch separately decoupled. Regulator current/voltage, ferrite/inductor selection, snubber, rail sequencing, brownout hold-up, PDR/boot, unused CSI, camera/SWD isolation and effective capacitance still need qualification. This is an alternative correction based on recovered 009, NOT a reconstruction of unavailable milestones 010–015.
