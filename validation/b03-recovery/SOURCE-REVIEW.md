# Independent review — recovered B0.3 engineering source

Date: 15 December 2026 (Europe/London owner context).
Reviewer: actual independent agent `/root/b03_independent_qa`.
Decision: PASS for a scoped draft source candidate / review PR. No manufacturing, power-up, flight, or final-main-merge approval.

## Exact scope

Base integration `89fda76c41a96b7b2acd956c9f39bcdcfb1c56fb`; public PRs 22–26; recovered common chain `9adb418 -> 1f8386a -> 7ede4fc -> 2fee6d2 -> 04f5436`; six recovered software changes ending in exact tree `980189f9fab92d1e67c929675e14104a97fdf567`. Independently reviewed via temporary replay commit `41844a5a56bb382d734c18f6051ca76afa745779` in an isolated shared clone. This review does not include later sequencer, drain, rail-route, frame, or private 48 mm study branches.

## Independent checks

- `public-five-equivalence.json`: every public branch has integration as its sole parent; the 75 changed paths (18/33/15/3/6) are disjoint; every resulting blob and mode exactly equals the review fixture; all other paths equal integration. Public fixture tree: `13988f7b2c0da8fbc9dfbf93b003b4728a2a9132`. Real merges from integration can retain the five public commits as ancestors while matching this exact tree. Subsequent source restoration must be explicitly compared to tree `980189f9` and not silently replace it with a hardware-study branch.
- `safety-boundary-tests-corrected-path.log`: 39 targeted tests pass, including native XML checks and mutations of pilot split, decoder/package pins, nonphysical boundary drivers, timer/DMA/resource assignments, RF image integrity and metadata. Command: `PYTHONPATH=validation python3 -B -m unittest validation.test_pilot015 validation.test_decoder015 validation.test_erc_boundary_overlay validation.test_fc_resources validation.test_integrity019 validation.test_rf019_replay -v`.
- Initial targeted invocation omitted `PYTHONPATH=validation`, so two existing tests using sibling imports failed to import. The original failed log is preserved. This is a runner invocation correction; no source changes were needed.
- Integration gate exits 0; production gate exits 2 because production evidence is absent. These are the intended engineering-draft outcomes. Release-gate code, purchasing hold and core AI link source are unchanged from integration.
- `publication-scan.json`: 190 changed/added tracked files, all text, no file above 1 MB; no common private-key/token/credential-assignment pattern hits; no file matches either prohibited 48 mm study input/output SHA. This is a scoped pattern and content check, not a guarantee about every possible credential encoding. The only nonregular tree entry is the existing pinned AnyLeaf submodule.

## Source findings

- `integrated/revb0/pilot015.py` parks PB8 on FC_VIDEO_DISABLE, preserves the fitting inhibit on Q620/R623/R624, and retains the VIDEO_EN pull-up. `firmware/targets/configs/WHOOPB0DEV/config.h` and `bf-nuron.diff` exclude PB8 from the linked GPIO lookup. Physical pilot-video isolation remains unqualified.
- The FC patch adds a lowest-priority diagnostics task. `down/down_task.c` has no motor, arming, navigation, video or AI actuator write path; the calibrated estimator stays unbound. The raw `nuronSampleTick` adapter is linked only into the null-motor variant and permanently refuses further acquisition after an armed entry. The resource comparison image contains normal motor code and must remain explicitly non-installable.
- `tvp5150_start.c`, `n657/stream.c`, `vision.c`, and `capture.c` retain permit/freshness checks and discard malformed, stale or out-of-order observations. They are callback/synthetic diagnostics, not a physical DMA or power-isolation implementation. A CPU stall still requires independent hardware containment.
- The simulator SDK's subprocess path is explicitly trusted local code, uses fixed argv without a shell, applies process limits and a 45 ms request deadline after its startup allowance, and revokes assist on timeout/failure. The pure policy parser does not use eval/import/property access. Simulator dynamics and vision are synthetic.
- ELRS replay keeps pinned dependency verification, checksum checks, credential/default restrictions, socket denial, and ephemeral build output. Bluejay keeps pinned reference comparisons and explicitly selects no board PWM or deadtime. Neither grants flash permission.
- Bitcraze MIT and ST BSD notices are retained alongside copied sensor tables. The Betaflight adapter is identified as GPL-3.0-or-later and GPL text is retained; no linked firmware image is in the reviewed source. AnyLeaf attribution remains with its existing pinned upstream.
- The external 48 mm return-path scripts require private input/output directories and preserve the prohibition on publishing those studies. They do not add that assembly to the 40 mm project.

## Required limits for publication

Keep the candidate draft and target integration. Update current status/provenance separately so historical test dates and statements about private review are not mistaken for new validation. Preserve all native ERC/DRC findings and ignored-check counts. Keep nonqualified HDI/clock boards labelled DRAFT/NOT FOR FABRICATION. Do not combine the power sequencer or later routing studies implicitly. Root may combine this independent review with the separately reported fresh software build and native comparison evidence; those runs are not claimed as this reviewer's executions.

Unresolved: whole-board electrical/placement/routing closure, rail sequencing/CTRL survival/hold-up, camera and UART power-off isolation, qualified parts/land patterns/stackup, complete reproducible device builds, calibrated sensing, physical thermal/RF/motor/flight work, and the independent fabrication gate. This approval establishes reviewable source preservation only.

## Added-history and candidate closure

`added-history-publication-scan.json` independently inspected all 259 new blobs reachable through the intended source parents (17 commits before the final assembly commit), including intermediate blobs no longer present in the final tree. All are text below 1 MB; no common secret pattern or forbidden 48 mm input/output hash matched. `candidate-ancestry.json` verifies final source candidate `3ebf4bc502ba97e0eb8383b0fe3476cefc4204ec` has exact tree `980189f9fab92d1e67c929675e14104a97fdf567` and retains all five original public PR commits plus all six software revisions and their common base as ancestors. The bounded draft publication approval applies to that candidate. New CI/status edits need their own diff review.
