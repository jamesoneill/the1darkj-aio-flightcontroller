# Rev B0 · consolidated KiCad draft

> [!WARNING]
> The local control routing study is the active PCB. First-article release is on hold.

Open the [cumulative project](control-routing/DRAFT-control-routing-NOT-FOR-FABRICATION.kicad_pro) with its [PCB](control-routing/DRAFT-control-routing-NOT-FOR-FABRICATION.kicad_pcb) and [local rules](control-routing/DRAFT-control-routing-NOT-FOR-FABRICATION.kicad_dru). The [routing plan and native checks](../routing017/) extend the [HDI parent](DRAFT-hdi-escape-NOT-FOR-FABRICATION.kicad_pro). Both use [JLCPCB's selected six-layer catalog stack](../../integrated/revb0/hdi016/PROCESS.md). Board-specific process acceptance is outstanding.

Open [the project](the1darkj-whoop-aio.kicad_pro) and [root schematic](the1darkj-whoop-aio.kicad_sch) in KiCad. Open the [separate placement study](DRAFT-placement-study-NOT-FOR-FABRICATION.kicad_pcb) directly in PCB Editor. It is deliberately separate from the final board filename.

The [assembly generator](../assemble_rev_b0.py) binds 30 child sheets to the root. Change the source in [integrated](../../integrated/) and regenerate from the repository root to avoid losing edits to generated sheets.

```bash
python3 hardware/assemble_rev_b0.py
python3 hardware/place_rev_b0_study.py
python3 hardware/render_rev_b0_study.py
python3 hardware/route_rev_b0_clock.py
python3 hardware/route_rev_b0_hdi.py
python3 hardware/routing017/route_controls.py
```

The [issue 15 clock board](DRAFT-clock-route-NOT-FOR-FABRICATION.kicad_pcb) adds four parts and 43 local F.Cu segments to the retained 158-site, 163-net pre-route study. Regeneration now needs native KiCad XML. See [scope, measured counts and limitations](../../docs/NURON-CLOCK-15.md). Both boards remain separate from the project PCB filename. No complete fit in the 40 mm outline has been demonstrated.

The [inventory](../../manufacturing/b0-component-inventory-DRAFT.csv) contains 425 bundled geometries awaiting approval, 42 draft land patterns, 58 unbundled geometries and eight missing footprint assignments. The [combined review](../../validation/combined-20261211/README.md) and the [016 handoff](../../docs/REV-B0-016-HANDOFF.md) describe earlier revisions.
