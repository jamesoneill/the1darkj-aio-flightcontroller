# Independent review — retained ARM reset correction

Date: 15 December 2026 (Europe/London owner context).
Reviewer: actual independent agent `/root/b03_independent_qa`, separate from the author.
Decision: PASS for the bounded engineering-source correction in commit `9522021fb8f36a07cc94756513d4b66139063295`, tree `4eed207efc24d63094d12b5ddf5745dac3ef7fdb`, relative to recovered parent `9690da9`. Keep the branch and study draft/inhibited. No fabrication, energising, physical, or final-main-merge approval.

## What was independently established

Fresh copies of both commits were generated in isolated reviewer worktrees and exported with native KiCad 10.0.8. The independent verifier imports neither the sequencer implementation nor its checker. It derives connections from those fresh XML exports and uses the manufacturer Boolean truth table.

After the descriptive local-net rename, exactly one of 2,071 endpoints changes: U3114 pin 6 moves from U3113's output (ARM_RD_N_LOCAL / renamed STAGE_QUAL_LOCAL) to HOLD_LOCAL. Component values, footprints and properties are equal. R3101 remains DNP. The move adds one reset input to U3109 HOLD fanout and removes that input from U3113; no component is added. This changes loading and still requires timing/analogue review.

For an already armed state with valid ideal supplies, stable clocks, HOLD retained and secondary rails not discharged, a sustained MAIN_VALID or PWR_ON fault no longer self-releases the GRANT reset by clearing ARM through loss of GRANT. All 24 asynchronous-reset update orders, both faults, and eight repeated stable samples pass. The former wiring self-releases reset in all 48 corresponding cases. Permit recovery alone does not restart RUN or the UART. Completed discharge clears HOLD and ARM; a still-high request creates no new GRANT clock edge. This is a settled Boolean counterexample/correction, not a pulse-width proof.

Official sources independently opened:

- Nexperia [74LVC1G74 Rev 18, Tables 3–5, p. 4](https://assets.nexperia.com/documents/data-sheet/74LVC1G74.pdf): pin 6 active-low asynchronous reset, pin 5 true output, active-low set kept inactive, positive-edge D capture.
- Nexperia [74LVC1G97 Rev 8.1, Tables 3–4, pp. 3–4](https://assets.nexperia.com/documents/data-sheet/74LVC1G97.pdf): pins C/B/A = 6/1/3 and output Y = 4; the eight-row truth table was used directly.

## Executed checks

- `sh integrated/revb0/sequence015/run.sh /workspace/scratch/30270b5cfd63/nuron-independent-evidence/native-retained-arm` — exit 0. Regenerated committed schematic and BOM match, 262,144 combinations and sequence tests pass, former reset connection is rejected by the explicit negative test. Native ERC itself correctly exits 5; the composed study retains **16 errors, 422 warnings and four ignored checks**. The uncomposed parent baseline in that script retains 16 errors / 424 warnings. No ERC issue is waived.
- Recovered parent `9690da9` independently regenerated with `generate.py` and freshly exported to `native-retained-arm-base.xml` — both commands exit 0.
- `python3 independent_retained_arm.py native-retained-arm-base.xml native-retained-arm/study.xml retained-arm-independent-fresh.json` — exit 0; source-independent endpoint comparison and adverse fault/reset-order checks described above.
- Candidate `check.py ... --prior-study native-retained-arm-base.xml` — exit 0; 634 component records unchanged and only the intended endpoint reconnects. This is supplemental implementation-checker evidence, not the sole independent test.
- `git diff --check 9690da9 HEAD` — exit 0; reviewer worktree clean.

Full logs: `native-retained-arm.log`, `native-retained-arm-base.log`, `native-retained-arm-prior-check.log`, `native-retained-arm-summary.json`. Independent executable review: `independent_retained_arm.py`; result `retained-arm-independent-fresh.json`.

## Remaining limits and approval scope

An early fault can end HOLD before the auxiliary rails have risen and thereby release ARM/reset. Short faults, clock/reset coincidences, extra clock edges during chatter, minimum reset pulse width, fanout/edge rate, RC charging/threshold variation, supervisor behaviour, CTRL depletion and real supply ramps remain unqualified. The review makes no claim that all physical reset pulses now have sufficient duration.

The unchanged branch's illustrative energy screen still reports a 0.8551 ms primary hold window versus 2.2542 ms AUX18 drain; that is already insufficient before additional delays. The separate `226c497` lower-resistance drain branch was deliberately not combined. No worst-case load/current, physical isolation, whole-board routing, complete population or firmware gate is closed by this fix.

This approval covers the single-endpoint delta and its regression evidence, not blanket approval of every recovered sequencer prerequisite. If published against integration, identify those prerequisites and keep the wider PR draft until reviewed. Do not blend this separate inhibited study into the reviewed `980189f9` software/common-hardware tree without a new explicit integration review.
