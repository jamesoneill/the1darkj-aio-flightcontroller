# Rev B0 · consolidated KiCad draft

> [!WARNING]
> HDI is the active routing study. The board is incomplete. Do not export manufacturing files or order parts.

Open [the separate HDI study](DRAFT-hdi-escape-NOT-FOR-FABRICATION.kicad_pro) with its matching [PCB](DRAFT-hdi-escape-NOT-FOR-FABRICATION.kicad_pcb) and [local rules](DRAFT-hdi-escape-NOT-FOR-FABRICATION.kicad_dru) together. Follow [the HDI notes](../../docs/NURON-HDI-16.md). The new geometry relies on the file names matching. Use the complete checkout for footprint references. The laminate has no confirmed cross-section.

Open [the project](the1darkj-whoop-aio.kicad_pro) and [root schematic](the1darkj-whoop-aio.kicad_sch) in KiCad. Open the [separate placement study](DRAFT-placement-study-NOT-FOR-FABRICATION.kicad_pcb) directly in PCB Editor. It is deliberately separate from the final board filename.

The [assembly generator](../assemble_rev_b0.py) binds 30 child sheets to the root. Change the source in [integrated](../../integrated/) and regenerate from the repository root to avoid losing edits to generated sheets.

```bash
python3 hardware/assemble_rev_b0.py
python3 hardware/place_rev_b0_study.py
python3 hardware/render_rev_b0_study.py
python3 hardware/route_rev_b0_clock.py
python3 hardware/route_rev_b0_hdi.py
```

The [issue 15 clock board](DRAFT-clock-route-NOT-FOR-FABRICATION.kicad_pcb) adds four parts and 43 local F.Cu segments to the retained 158-site, 163-net pre-route study. Regeneration now needs native KiCad XML. See [scope, measured counts and limitations](../../docs/NURON-CLOCK-15.md). Both boards remain separate from the project PCB filename. No complete fit in the 40 mm outline has been demonstrated.

The [inventory](../../manufacturing/b0-component-inventory-DRAFT.csv) contains 427 bundled geometries awaiting approval, 39 explicit drafts, 58 missing geometries and nine missing assignments. The [combined review](../../validation/combined-20261211/README.md) and the [016 handoff](../../docs/REV-B0-016-HANDOFF.md) describe earlier revisions.
