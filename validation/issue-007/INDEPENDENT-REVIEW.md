# Independent implementation review — 11 December 2026

Coordination: issues #3–#8. This review concerns bounded source changes to an **unfinished engineering prototype**. It approves neither fabrication nor flight. Original integration baseline: `532f879f7d58da1a831ba4c8ba548c7789764eaf`.

## Scope and conclusions

| Lane | Reviewed candidate | Independent evidence | Finding / limit |
|---|---|---|---|
| Flight #5 | `45d02f0` plus parser correction `6681948a245bb477b91b4b263ba3291b06751d9e` | MSVC C11 `/W4 /WX` host receiver compile/run passed; 16 Python resource mutation tests passed | Stateful rejection clears advice, preserves replay history and expires silence under the documented FC clock/poll contract. No target firmware or motor authority is established. |
| Layout #6 | `c9d50a5a416716fb50499ebcff5a564cb749cc94` | Six placement regressions passed; independent native KiCad full-severity DRC exited 5 with 57 clearance errors, 711 warnings, 400 unconnected items and five ignored checks | Three courtyard overlaps removed by exactly two testpoint moves. No routing or footprint clearance approval. |
| RF #4 | `d72fb201835b2908058cb2f994e379aff27e4842` plus `8087ebddd7632a0c18534faff07572d44e600961` | Eleven mutations passed; verifier accepted the fresh native power-candidate netlist across 58 critical endpoints per copy | Source/current contract agree on SX1281, dedicated ELRS supply and UART direction. No RF qualification or ELRS target binary. |
| Power #3 | `06c860213a04172cdb08818db35723ae3a592937` | Four boundary-overlay, ten N657 and four exact historical-migration tests passed; independent native XML export exited 0 and ERC exited 5 with 16 errors, 1,083 warnings and four ignored checks | Netlist confirms actual BOOT0 resistor, unused CSI grounds and common SMPS switch node. Combined regressions remain a separate integration check. |
| Docs #8 | `74fde71380e17db1c43233c2d87a58796d07789e` | Read all three changed Markdown files against baseline and source | Baseline/pending work distinguished. Final status must refresh purchasing-hold/RF text and use full-severity native commands after lane handoff. |

## Review changes required and resolved

The original FC resource parser ignored a valid spaced `# define` override. The flight agent corrected whitespace handling and C line-splicing order, and added spaced/split duplicate and continued-comment cases. Independent rerun passed all 16 mutations. This closes the parser robustness finding; the audit remains explicitly limited to a provisional standalone resource fragment.

Separate independent review of validation #7 identified that ignored native checks and omitted exclusion severities could bypass an otherwise empty report. Follow-up `b300c5d3a01fa71ac12cf7b874c164257e2fe28c` requests `--severity-all`, requires complete error/warning/exclusion coverage and blocks all ignored checks without an allowlist. Twenty-one dedicated interlock tests pass. The separate assessor independently reran all 21 tests and confirmed both high-severity findings closed, with no high finding in the bounded hardening. General full-schema validation remains partial; the critical sections fail closed and the producer is the fresh native command.

Layout historical preservation tests now apply an exact migration for TP1501 `(106.5,119.5) -> (106.5,120.0)` on B and TP1601 `(128.75,130.25) -> (128.5,133.25)` on F. The helper rejects unexpected historical anchors and retains all unrelated row fields. Independent inspection found no native DRC rule or exclusion change.

The power source intentionally changes generated sheets 03, 04 and 13. Historical byte-preservation regressions must account for only those reviewed changes through an exact migration or equivalent evidence; they must not be broadly skipped. The power owner added a static, reviewed exact source patch and two-pad-net migration, with four positive/negative regression tests. Those tests passed independently; no whole-sheet skip was introduced. Full Linux CI on the combined commit remains mandatory.

## Power design source review

[ST AN5967 Rev 7](https://www.st.com/resource/en/application_note/an5967-getting-started-with-hardware-development-for-stm32n6-mcus-stmicroelectronics.pdf), section 3.4, Table 5 and footnote 1, supports grounding unused CSI supplies while leaving all unused CSI signals open. Independent native XML confirms U1301 P8/R7 on GND and H1/H2/H3 together on `AI_SMPS_SW`; the latter retains one representative output for driver checking. R1301 connects `AI_BOOT0`/U1301 B2 to GND. The nonphysical IF1 boundary becomes passive, and redundant FC flags are removed; no blanket new power flags are added.

The 16 remaining ERC errors comprise 14 undriven power inputs: four camera/decoder, four ESC, one GNSS, four N657 and one control-reservoir input; plus two open-collector status outputs connected to the declared ground power output on sheets 20 and 25. These findings need engineering resolution, including separating genuine missing sources from passive-filter modelling. BOOT1/camera-clock startup, all supply sequencing, ratings, land patterns, isolation and physical behavior remain unqualified.

## Independent commands executed

Each Python command used `C:\Program Files\KiCad\10.0\bin\python.exe`; native checks used KiCad CLI 10.0.8. Commands ran in the relevant isolated lane worktree, not the original user checkout.

```text
-m unittest discover -s validation -p test_fc_resources.py -v        -> 16 tests OK
-m unittest discover -s validation -p test_placement_courtyard006.py -v -> 6 tests OK
-m unittest discover -s validation -p test_rf_contract.py -v          -> 11 tests OK
-m unittest discover -s validation -p test_erc_boundary_overlay.py -v -> 4 tests OK
-m unittest discover -s validation -p test_n657_bga.py -v             -> 10 tests OK
-m unittest discover -s validation -p test_power_review003.py -v      -> 4 tests OK
rf/verify_integrated.py --native-netlist <fresh power XML>             -> PASS_CONNECTIVITY_ONLY_NOT_RF_QUALIFIED
kicad-cli sch export netlist --format kicadxml -o <scratch XML> hardware/rev-b0/the1darkj-whoop-aio.kicad_sch -> exit 0
kicad-cli sch erc --severity-all --exit-code-violations --format json -o <scratch JSON> hardware/rev-b0/the1darkj-whoop-aio.kicad_sch -> exit 5
kicad-cli pcb drc --severity-all --exit-code-violations --format json -o <scratch JSON> hardware/rev-b0/DRAFT-placement-study-NOT-FOR-FABRICATION.kicad_pcb -> exit 5
```

For the independent host C run, a scratch batch called Visual Studio `VC\Auxiliary\Build\vcvars64.bat`, then:

```text
cl /nologo /std:c11 /W4 /WX /O2 firmware\ai_link.c firmware\test_ai_link.c /Fe:<scratch executable> /Fo:<scratch directory>
<scratch executable>
```

Both compile and execution succeeded. Output reported receiver replay/CRC/safety, expiry/no-revival, sequence/timestamp wrap and null/zero-output rejection passing. This MSVC run does not replace required GCC AddressSanitizer/UBSan Linux CI.

## Remaining acceptance

Retain draft PRs until automated checks and independent review for their exact feature commit are complete. Re-run the full combined suite and fresh native checks after all generators; report the actual combined commit and any unresolved contradiction. A physical first article, complete routed board, qualified BOM and target firmware are absent. Integration-policy success does not change those holds. No merge to `main`, order, fabrication or flight is authorised by this review.

## Exact native provenance

The final power source was hashed immediately before and after the independent native export/ERC; the complete generated schematic/library/project manifest stayed identical. The manifest digest uses sorted POSIX relative-path/SHA256 pairs encoded as compact JSON. This establishes the checked source snapshot separately from later combined generation.

| Artifact | SHA256 |
|---|---|
| Power generated-CAD input manifest | `3a24755335ac091781f74ea12662c417db223b7be0a57c4b918bdedbe02cf858` |
| aio-final-independent-power-erc.json | `e9a42b261be35feead2e6773ef2334410bce358614fc5875064e04c102cc10e3` |
| aio-final-independent-power-netlist.xml | `b8dca78ffa48c756dae093fe0229d64af020b1b57dfc201f7849fc15108b264c` |
| Independent layout DRC report | `e3853ac24d6987ae93d512cb229c66fdeffb022b6cb444495424028dd32979a0` |
| Power source hardware/rev-b0/the1darkj-whoop-aio.kicad_sch | `36cefe45cb1a6335d3e79232290a78402cad13da1598ef3949d6bec66c3fbff1` |
| Power source hardware/rev-b0/sheets/03-flight-imu.kicad_sch | `5baca92ad31800b2adde7db3d6cf8c765ae241d46db46e8114dd959c3168c4f3` |
| Power source hardware/rev-b0/sheets/04-flow-tof.kicad_sch | `a4d0986dc15ff19f8274bec83a61095dcee37afae6a0f740181984cd82d74863` |
| Power source hardware/rev-b0/sheets/13-ai-n657-bga.kicad_sch | `d1f806ac52eb84999153e484c3c053b8d265f164b433d5f81d0563ce49447651` |

Native checks were generated in scratch and reviewed from their JSON/XML; only hashes and findings are added here, avoiding duplicate raw artifacts. The baseline raw reports in this directory remain the separate original snapshot. The power worker reports 1,070 warnings while this independent full-severity rerun reports 1,083. Baseline runs likewise differ by 13 warnings (worker 1,069; independent 1,082). Both agree on 24 -> 16 errors and a one-warning increase. The independent run has 68 footprint-link warnings. The environment/library cause of the stable warning-count difference is not established; retain both results and report the final combined run separately. No check or finding was suppressed to reconcile the counts.
