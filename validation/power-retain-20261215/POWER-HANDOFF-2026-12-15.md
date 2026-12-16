# Nuron Power/AI handoff — 15 December 2026

## Completed bounded correction

Source commit: `9522021fb8f36a07cc94756513d4b66139063295` on `agent/power/15-b03-retain-armed-reset`, based on recovered `9690da9abbfbccd5a0148884de551e249a40ba05`.

Working tree: `/workspace/scratch/30270b5cfd63/nuron-power-review`.

The native sequencer child now connects U3114.6 to HOLD_LOCAL. Revoking GRANT no longer immediately clears the ARM history that asserted the grant reset during a sustained permit fault. U3113 output is renamed STAGE_QUAL_LOCAL; it still masks RUN through U3129. No parts or population states change. R3101 remains DNP. This is a separate, inhibited schematic study, not an integrated or routed board.

Independent QA accepted the bounded source delta. Its fresh native exports and independent pin-graph evaluator are recorded in `/workspace/scratch/30270b5cfd63/nuron-independent-evidence/POWER-REVIEW.md`. QA did not approve energisation or fabrication.

## Executed verification

| Check | Observed result | Evidence |
|---|---|---|
| KiCad generation, netlist export and ERC | KiCad 10.0.8; expected ERC exit 5; 16 errors, 422 warnings, 4 pre-existing ignored checks in the study | `revised.log`, `revised/study.json` |
| Native delta against recovered parent | 2,071 endpoints; 634 unchanged component records; one electrical pin reassignment after local-net rename | `revised-compare.log` |
| Structural mutations and digital regression | 377 endpoint substitutions plus fitting R3101 rejected; 262,144 static combinations; sustained fault/recovery checks pass | `revised-compare.log` |
| Old reset wiring negative control | Rejected specifically for self-released grant reset during sustained PWR_ON loss | `revised-compare.log` |
| Full A8 command | Exit 1: LeakSanitizer reports unsupported ptrace environment | `a8.log`, `mandatory-status.json` |
| A8 diagnostic rerun with only leak detection disabled | Exit 0; A8/A7/ECO 128/128; AddressSanitizer and UBSan retained; LeakSanitizer coverage absent | `a8-no-lsan.log`, `a8-no-lsan-status.json` |
| Integration release gate | Exit 0 | `integration.log` |
| Production release gate | Exit 2, expected block: missing manufacturing/production-evidence.json | `production.log` |

The source includes the exact reproduction commands and native log in `integrated/revb0/sequence015/`. Regression ran in a disposable checkout, preserving historical reports in the source worktree. No CI rule or production gate was weakened.

## Second-step investigation: early fault remains blocked

When a fault occurs before the auxiliaries rise, END can already be true. HOLD can then fall immediately after grant revocation, clearing ARM and releasing the grant reset. The accepted correction guarantees retention only while HOLD remains asserted under the model's stable-event assumptions. It establishes no minimum pulse width for early shutdown.

The official [Nexperia 74LVC1G74 Rev 18](https://assets.nexperia.com/documents/data-sheet/74LVC1G74.pdf), tables 9–11, requires reset-low pulse width and reset-to-clock recovery under stated supply and loading conditions. At 3.0–3.6 V, the listed minima are 2.7 ns and 1.2 ns respectively. These cannot be treated as guarantees for an unbounded control rail, unspecified pin loading or coincident request/reset edges. The same document's table 7 lists 10/20 ns/V input-transition limits. The direct 10 kΩ/1 nF RC clock paths require explicit review against those limits despite the general description's Schmitt wording.

[TI TPS3808 Rev N](https://www.ti.com/lit/ds/symlink/tps3808.pdf), section 6.6, specifies 12–28 ms release delay for CT open at its stated supply and load conditions. That applies to the supervisor. It does not supply a minimum PWR_ON pulse, prove the complete grant-reset path, or keep logic functional after CTRL collapses. Section 7.4.3 identifies undefined reset behaviour below its power-on-reset supply threshold.

I considered retaining ARM until a new EN-low interval instead of until HOLD ends. This would remove the HOLD dependency but requires a separate valid-control startup-reset path, proof of the request-low interval, and CP/RD ordering. No extra topology was committed: a new RC timeout or a nominal simulator delay would not establish those missing bounds.

Before a further circuit can be called timing-qualified, establish:

- The minimum fault duration delivered at the permission inputs and the minimum request-low interval at the latches, including firmware and brownout cases.
- The guaranteed CTRL voltage/current envelope during startup, request transitions and shutdown through the existing 440 Ω feed.
- Pin loading and output-transition bounds, including the additional HOLD fanout, and RC clock threshold/recharge behaviour.
- Worst-case reset assertion/release and CP skew. A sequence of ideal stable events is insufficient.
- Worst-case MAIN/AON and all auxiliary load/capacitance/decay bounds. The separate 6.8 Ω discharge study does not establish them; its illustrative 1 W case still loses retention margin before control delays.

CTRL loss can still clear HOLD before all secondary domains have decayed. MAIN/AON ramp matching, filtered-domain decay, power-off isolation, PE3 firmware integration, placement/routing and physical failure tests remain open. The power lane makes no energisation, fit, efficiency, mass, autonomous-flight or fabrication-readiness claim.
