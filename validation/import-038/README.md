# Source import verification · 10 December 2026

**Engineering review only. Fabrication and production are blocked.** The tested source is [2f10992](https://github.com/jamesoneill/the1darkj-aio-flightcontroller/commit/2f10992d7008e8cf670ea630fa3bbe173a9df4d4).

## Original Git history

The [milestone 038 bundle](../../history/rev-b0-ai-038-branches.git.bundle) contains 44 original commits and [40 branch tips](../../history/refs-038.txt). All are ancestors of the tested source. The 38 agent branches keep their names. The previous main and integration tips live at `archive/038/main` and `archive/038/integration`.

The 038 baseline contains 30 tips. Four other lines ending at 010, 015, 017 and 020 cover the remaining ten. The merge retained the newer consolidated circuits and restored the missing standalone 010 symbol and footprint tables, plus the 010 and 012 design notes. The earlier documents carry a supersession notice. The original branch tips retain the exact alternatives for comparison.

The first import job created 19 refs. GitHub required workflow permission for older revisions, so the authenticated repository connection created the remaining 21 refs. A fresh fetch matched all original IDs. The temporary import workflow was removed. Independent review covered source integrity and public distribution, including the existing component library notices. It grants no hardware approval.

```bash
git fsck --full
(cd history && sha256sum -c SHA256SUMS)
git bundle verify history/rev-b0-ai-038-branches.git.bundle
while read -r revision ref; do
  git merge-base --is-ancestor "$revision" HEAD || exit 1
done < history/refs-038.txt
git diff --exit-code 789c27c HEAD -- hardware/rev-b0/sheets/ 'hardware/rev-b0/*.kicad_pcb' firmware/
```

Run the comparison against the tested revision to reproduce this import. Subsequent engineering changes may legitimately differ.

## Checks from a fresh GitHub clone

| Check | Result |
|---|---|
| [Combined regression](combined.log) | Passed including A8, ELRS, AI power and 28 decoder standby cases |
| [Validation discovery](unittest.log) | 106 tests passed |
| RF reference | Verified the populated AnyLeaf submodule at `7302cdf9603394e0e5582ab852437479b31553e1` |
| Integration guardrails | Passed. The purchasing hold remains active. |
| Production gate | Exit 2. The approved production evidence manifest is missing. |
| Target firmware and physical validation | Outstanding |

Python 3.12.16 and GCC 14.2.0 were used. LeakSanitizer could not operate under the local tracer, so the combined local run used `ASAN_OPTIONS=detect_leaks=0`. AddressSanitizer and UBSan remained enabled. The CI workflow uses its normal sanitizer defaults. Paths in the host logs were shortened for portability. Generators refresh some legacy library tables and reports. They left the consolidated hardware unchanged.

```bash
git submodule update --init
python3 rf/verify_reference.py
python3 validation/run_b0_combined.py
python3 -m unittest discover -s validation -v
python3 scripts/release_gate.py --phase integration
python3 scripts/release_gate.py --phase production
```

## Native KiCad 10.0.8

The original top-level `instances` record prevented KiCad from loading the schematic. The root generator now uses `sheet_instances` for page 1. The 30 child sheets and the placement PCB are byte-identical to 038. Native XML export loaded 31 pages and found 470 schematic nets and 533 component references, exactly matching the inventory after removing seven power flags. This comparison checks reference coverage only.

| Report | Result | Open errors |
|---|---|---|
| [Schematic ERC](erc.json) | Exit 5, 24 errors and 1,082 warnings | 15 undriven power inputs, eight pin conflicts and undriven BOOT0 at U1301 B2 |
| [Placement DRC](drc.json) | Exit 5, 60 errors, 711 warnings and 400 separate unconnected items | 57 clearance faults and three overlapping courtyard pairs |

The courtyard pairs are TP1601/R1601, TP1601/L1601 and TP1501/C1503. The schematic report includes 1,000 off-grid endpoint warnings. Counts reflect the reported results and may be capped. The placement PCB has no tracks or vias. A full routed board still needs its own DRC and schematic parity check.

Run each native check separately from the repository root. Both rules checks return a nonzero status while violations remain.

```bash
kicad-cli sch export netlist --format kicadxml -o /tmp/b0-netlist.xml hardware/rev-b0/the1darkj-whoop-aio.kicad_sch
kicad-cli sch erc --exit-code-violations --format json -o /tmp/b0-erc.json hardware/rev-b0/the1darkj-whoop-aio.kicad_sch
kicad-cli pcb drc --exit-code-violations --format json -o /tmp/b0-drc.json hardware/rev-b0/DRAFT-placement-study-NOT-FOR-FABRICATION.kicad_pcb
```
