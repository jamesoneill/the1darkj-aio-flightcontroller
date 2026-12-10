# Rev B0 · consolidated KiCad draft

> [!WARNING]
> The board is unrouted. Do not export manufacturing files or order parts.

Open [the project](the1darkj-whoop-aio.kicad_pro) and [root schematic](the1darkj-whoop-aio.kicad_sch) in KiCad. Open the [separate placement study](DRAFT-placement-study-NOT-FOR-FABRICATION.kicad_pcb) directly in PCB Editor. It is deliberately separate from the final board filename.

The [assembly generator](../assemble_rev_b0.py) binds 30 child sheets to the root. Change the source in [integrated](../../integrated/) and regenerate from the repository root to avoid losing edits to generated sheets.

```bash
python3 hardware/assemble_rev_b0.py
python3 hardware/place_rev_b0_study.py
python3 hardware/render_rev_b0_study.py
```

[Native KiCad checks](../../validation/import-038/) found errors in the power connections, pin types and BOOT0 drive. The placement study has 158 electrical footprints, four mounting holes, 162 named nets, no tracks and no vias. Of 532 on-board symbols, 374 still need placement. The study does not establish that the complete circuit fits in 40 × 40 mm.

The [inventory](../../manufacturing/b0-component-inventory-DRAFT.csv) includes 426 unapproved bundled footprints, 38 explicitly draft land patterns, 59 missing geometries and nine missing assignments. Qualification of the BGA, power sequencing, thermal behaviour, EMI, antenna clearances and pilot video isolation remains open. The [016 handoff](../../docs/REV-B0-016-HANDOFF.md) records an earlier baseline.
