# Nuron Rev B0 · inhibited hardware sequencer trial

15 December 2026 · [Issue 15](https://github.com/jamesoneill/the1darkj-aio-flightcontroller/issues/15) · Local draft on recovered permit-loss trial `9690da9`, warm request trial `b00885d`, UART rearm study `569e779` and rail audit `b6311c4`. Independent review outstanding. Keep R3101 unpopulated. Do not power or fabricate.

## Decision

This is a discrete electrical comparison. It adds **100 sites including 99 fitted candidates** to the current inventory, taking the trial to 633 physical sites, 600 fitted. It would significantly increase area and mass. No placement, measured mass, supply-current budget or endorsement of this architecture follows. Keep this separate from the current 40 mm study. It exposes the control logic and two failure cases before any attempt at a more compact implementation. The original assembled design remains unchanged.

The power workstream owns this new child and a derivative of sheet 13. PE3 is allocated only in this variant. Coordinate with the N657 firmware, packaging, layout and validation workstreams before porting. Root, tables and child files come from the existing project. The generator refuses a changed PE3 no-connect anchor and only writes into a new directory.

## Circuit

- U3101 translates U101 PB2 to the VBAT domain. R3101 is DNP, R3102 pulls OE low and R2404 holds the upstream request low. U2402 retains its restart interlock. The FC does not drive a VBAT logic input directly. No processor can bypass the missing link through software. Check PB2 boot bias and both translation-domain ramps before any review of this interlock.
- U3102–09 use both comparator pairs, the existing battery and reservoir supervisors, and control validity. U3109 now samples on delayed qualified LIVE after U3132 grants the request. MAIN and AON have distinct buffers supplied from their common upstream AI input. When permission disappears the latch holds while control power remains valid until the blanking interval ends and all four discharge indications agree with AUX18 PG low.
- Main validity and PWR_ON qualify the secondary start. U3114 sees a delayed clock and retains the armed state until HOLD ends. U3116 separately vetoes RUN when MAIN_VALID, PWR_ON or LIVE is low. The first trial allowed a short PWR_ON bounce to restore outputs before decay. U3129 and R3109/C3154 now require a new delayed edge with loads discharged. R3105/C3152 add a second delay. Discharge requires both the fast and delayed requests low, while the secondary sources require both high. The existing U2901–03 veto still operates. Both RC products are nominally 10 µs. Actual threshold crossings, timing skew, slow-edge current and discharge blanking are unqualified.
- U3123 senses MAIN with its open-drain output connected to C2 through R3107. C3153 provides a 1 nF trial filter. The secondary start path does not depend on NRST release. U3124–26 qualify U1401 OE by reset level, PE3 application readiness, the auxiliary 1.8 V PG indication and the secondary command. R3108 keeps PE3 biased low. This requires a future application contract and excludes use of TRACED0. No N657 firmware change or real boot is claimed.
- The trial changes no previous connection except U1301 C15. U3101 and C3101 add a real FC-rail load. A common battery or component fault could still affect the pilot domain. Verify supply loss, isolation and manual recovery independently.

## UART recovery correction after independent review

On the previous circuit, forcing PE3 high while dipping either NRST or AI_1V8_PG reopened the UART when the signal recovered. Independent QA reproduced both sequences from the historical XML. The results remain in the original commit. See [the prior check](native.log).

U3124 and U3125 produce LINK_LOCAL from reset release, the auxiliary PG signal and AUX_LOCAL. LINK_LOCAL clears the new U3130 latch asynchronously on loss and separately masks OE through U3126. U3130 takes **raw PE3** on CP. Using a gated clock would introduce a rising edge on recovery even if PE3 stayed high. Data and preset are tied to the local AI MAIN rail. U3131 requires both PE3 and latched permission. Only the UART permission path changes. The added 74LVC1G74DC, 74LVC1G97GW and two 100 nF bypasses use existing candidate families. Their added mass, load and fit remain unqualified.

| Event in the digital model | Prior OE | Revised OE |
|---|---:|---:|
| Application ready under stable rails | 1 | 1 |
| NRST or AUX18 PG falls | 0 | 0 |
| Signal recovers while PE3 remains high | 1 | 0 |
| Application drives PE3 low | 0 | 0 |
| New rising PE3 edge while eligible | 1 | 1 |

For 3.0–3.6 V and the specified loads, [74LVC1G74 Rev 18 §11 pp. 7–8 and fig. 5](https://assets.nexperia.com/documents/data-sheet/74LVC1G74.pdf) lists 2.7 ns minimum RD low width and 1.2 ns minimum recovery before the rising CP edge. These apply at the latch, not upstream of the gates. The model exercises distinct stable events and cannot prove edge coincidence, pulse filtering, rail collapse or reset recovery timing. The application must keep PE3 low during boot and re-qualify after a fault. The proposed board gives no independent software notification of a PG dip. Without a new edge, OE remains inhibited. No heartbeat, physical fault recovery, detection of an application stalled during valid power, or end-to-end failsafe is established.

## Fresh warm restart study

Previously, U3109 saw a clock only when the reservoir and battery supervisors became ready. A re-request after a full shutdown while the reservoir stayed charged could never start MAIN. The historical replay in [native-rearm.log](native-rearm.log) reproduces the defect.

U2402 and U2403 still enforce the battery-qualified fresh request. U3132 samples the resulting EN rising edge under valid control power. It checks that HOLD and MAIN_VALID are both low. When reservoir observation is valid it also requires END, the quiet and fully discharged indication. Cold charging can begin while reservoir monitors are unpowered. The U3109 clock then waits for U3132 permission, EN, battery and reservoir readiness. R3111 and C3155 delay that edge. At that edge END must be true and MAIN_VALID low to initiate primary power. A rejected edge cannot be remedied by discharging later with EN still high. While HOLD is active, loss of EN or either supply indication clears U3132. HOLD remains active during the commanded discharge while CTRL remains valid. See the measured net assignments and test counts in [native-warm.log](native-warm.log).

The new stage adds one 74LVC1G74DC, seven 74LVC1G97GW, eight local bypasses, a 10 kΩ resistor and 1 nF capacitor. The 10 µs nominal time constant repeats an existing trial network. It is not a guaranteed delay. Check added CTRL current, inrush via the 440 Ω feed, leakage, logic thresholds during all ramps, loading of all supervisor pull-ups, switch skew and handoff to the RC clocks. No mass savings are claimed. The timing and package references below apply to this derivative as well.

**Hold.** This model only checks settled events. It assumes cold monitor signals settle before qualification. A quick retry during HOLD can present EN to CP in the same interval that the reset chain releases U3132. A stale grant can also briefly expose LIVE before propagation settles. No minimum request pulse, CP versus RD recovery, RC recharge, setup or hold timing is qualified. A nominal MAIN_VALID low is insufficient to prove actual MAIN and AON discharge. A brownout before HOLD first asserts can recover while a prequalified request is pending. Uncommanded activation cannot be ruled out. Keep R3101 absent.

## Retaining a running fault

During independent review of `b00885d`, dropping MAIN_VALID or PWR_ON and waiting for full auxiliary decay could restart the secondary supplies when the permit returned while EN stayed high. The PE3 edge check blocked UART but the power conversion restarted. The revised sheet adds three 74LVC1G97GW gates and three bypasses to the first trial. Their control-domain power and placement are unqualified. The two corrections together add 24 fitted candidates relative to `569e779`.

* In `9690da9`, U3116 suppressed RUN directly on lost permission. U3114 remembered that the secondary stage armed until primary permission cleared. While armed, U3140 and U3141 passed a lost permit to the asynchronous reset of U3132, which revoked the grant and cleared U3114. A stable recovery of MAIN_VALID or PWR_ON alone could not clock a new primary grant. Before the first ARM edge these signals could be low during normal startup. The feedback defect in this version is corrected below.
* U3142 requires AUX18 PG low alongside the four discharged indications. U320.8 is open drain with R322 to AI MAIN. [TI TPS62823 SLVSDV6C §8.3.3 table 1, p. 8](https://www.ti.com/lit/ds/symlink/tps62823.pdf#page=8) specifies a low indication during disable and UVLO. An unexpected high blocks ordinary release rather than being treated as proof of discharge. This additional veto needs level, leakage and transient checks at actual CTRL and MAIN voltages. A low indication cannot independently establish discharge.
* The clear pulse formed by that asynchronous feedback path was not bounded. An abbreviated glitch, asynchronous edge coincidence, expired CTRL, unsensed rails or an ambiguous PG signal could invalidate the results. PG stuck high could prolong HOLD until the energy reservoir is depleted. PE3 still has no independent heartbeat.

Both fault sequences and late RC events run in [native-permit.log](native-permit.log). The two earlier witnesses are preserved in Git. This change requires new independent timing, power and fitted-area review. R3101 remains DNP.

## Retain armed history during a sustained fault

Inspection of recovered `9690da9` found a circular reset path: permit loss clears GRANT; loss of GRANT clears ARM through U3113; loss of ARM then releases the same GRANT reset through U3140/U3141. Even a sustained permit fault therefore produces only a propagation-dependent reset pulse. The existing settled-event model assumed this pulse had already cleared U3132 and could not establish its physical duration.

This derivative makes **one electrical endpoint change: U3114 pin 6 moves from U3113 output to HOLD_LOCAL**. U3113 output is renamed from ARM_RD_N_LOCAL to STAGE_QUAL_LOCAL because it now qualifies RUN through U3129 without resetting U3114. There are no added components, changed candidates, new functions or population changes. The 100-site study, including R3101 DNP, is retained.

After ARM has been set, a sustained MAIN_VALID or PWR_ON fault now keeps GRANT reset low while HOLD remains high. Revoking GRANT alone cannot erase the armed history that generated the fault. U3129 and U3116 still require LIVE, so ARM remaining high cannot restart the auxiliaries if the permit recovers during discharge. ARM clears when HOLD ends. A fresh valid request after completed shutdown remains required to start again.

This uses the active-low asynchronous reset on pin 6 and true output on pin 5 in [Nexperia 74LVC1G74 Rev 18, tables 3–5](https://assets.nexperia.com/documents/data-sheet/74LVC1G74.pdf#page=4). The unchanged mux mapping follows [74LVC1G97 Rev 8.1, tables 3–4](https://assets.nexperia.com/documents/data-sheet/74LVC1G97.pdf#page=3). Both official documents were retrieved on 15 December 2026. Reset pulse width and recovery constraints still apply at the latch; holding a settled fault is not a guarantee of glitch capture or timing closure.

The regression requires GRANT reset to remain asserted through four repeated settled states for both sustained permit faults, checks a permit recovery before discharge, and checks ARM clears at completed shutdown. Reconnecting U3114.6 to STAGE_QUAL_LOCAL reproduces the original self-release and must fail. Native comparison verifies every original endpoint other than this intentional reassignment is electrically preserved, after the local-net rename. The native report and comparison are recorded in `native-retain.log`.

**Still inhibited.** An early fault while the auxiliaries are already discharged can let HOLD end quickly and release this reset; no minimum low width is established for that case. Short fault pulses, simultaneous CP/RD edges, CTRL depletion, RC threshold and recharge times, supervisor startup, primary rail decay, MAIN/AON tracking and the independent energy deficit remain unqualified. This branch deliberately does not combine the separate `226c497` 6.8 Ω drain study or change its load assumptions. No energy, routing, firmware, footprint or fabrication gate is closed by this correction.

## Quantitative limits and blockers

[ST AN5967 Rev 7 §§3.5.1–3.5.3, pp. 8–11](https://www.st.com/resource/en/application_note/an5967-getting-started-with-hardware-development-for-stm32n6-mcus-stmicroelectronics.pdf) requires tracked MAIN/AON ramps, including the 50 mV limit above 0.6 V and 250 µs crossing constraints. Two logic commands cannot guarantee the actual regulator ramps. Auxiliary rails must drop below 0.6 V before MAIN can leave its valid region. The four monitors do not observe every filtered domain. Loss of CTRL validity can truncate MAIN. No robust brownout sequence, switch-off timing bound or immunity to rearming during chatter is established.

In the inherited [037 model](../../../docs/AI-MAIN-RETENTION-037.md), 752 µF from 3.0 V to 2.8 V at 0.5 W yields 0.8551 ms under its stated ESR and leakage assumptions. For a sensitivity point of 44 µF effective AUX18 capacitance, R2801 at +1%, ideal FET and no other loads, decay from 1.8 V to the [TLV6700](https://www.ti.com/lit/ds/symlink/tlv6700.pdf) low-end 0.387 V comparator threshold takes 2.2542 ms. The capacitance and load are illustrative. The comparison leaves no demonstrated margin for detection and active discharge. Device currents, core and filter decay, line loss and independent return paths remain open.

[ST DS14791 Rev 11 table 18 p. 99 and table 72 p. 178](https://www.st.com/resource/en/datasheet/stm32n657z0.pdf) identifies PE3, the NRST pull-up range of 30–50 kΩ, 10 nF maximum external capacitance and 0.65 V maximum low level. With 3.6 V, a 30 kΩ pull-up, illustrative 1 µA additional leakage, R3107 at +1% and a 0.4 V sink, static reset low screens at 0.5222 V. Initial ideal current through 990 Ω is at most 3.64 mA at that voltage. [TI TPS3808 Rev N tables 5-1 and 6.5, pp. 4–6](https://www.ti.com/lit/ds/symlink/tps3808.pdf) specifies the 0.4 V limit at 1 mA and VDD at least 1.8 V. The transient and timing at this different load require review.

[Nexperia 74LVC1G97 Rev 8.1 tables 3–8](https://assets.nexperia.com/documents/data-sheet/74LVC1G97.pdf) and [74LVC1G74 Rev 18 tables 3–5](https://assets.nexperia.com/documents/data-sheet/74LVC1G74.pdf) supply the mux and FF pin and logic definitions. [TI TXU0101 Rev A table 4-1](https://www.ti.com/lit/ds/symlink/txu0101.pdf) and [TXU0202 Rev A §9.3](https://www.ti.com/lit/ds/symlink/txu0202.pdf) define the translators. Verify all receiver thresholds over varying battery, control and switched rails. Include the effect of the pre-existing 440 Ω feed and the new bypass capacitors. The reused DBV, SOT and passive land patterns remain provisional.

## Reproduce

From the checkout root with KiCad 10.0.8 and Python 3, run

```sh
out=$(mktemp -d)
sh integrated/revb0/sequence015/run.sh "$out/review"
```

For the explicit native delta, first run the same command in a separate checkout of `9690da9` to create its `study.xml`, then add:

```sh
python3 -B integrated/revb0/sequence015/check.py "$out/review" --prior-study /path/to/prior/study.xml
```

Open `study/the1darkj-whoop-aio.kicad_sch` in that review directory. The native XML has 2,071 assignments. The audit rejects 377 endpoint substitutions plus loading R3101. It checks 262,144 static Boolean combinations, both phases of a request, three rebound cases, sustained permit-loss reset retention and the original ERC error identities. The run succeeds only with both native ERC checks returning 5. All 16 errors remain, warnings fall from 424 to 422 and four ignored checks remain. See `native-retain.log` for this derivative and [native-permit.log](native-permit.log) for its parent.

The digital exercise assumes valid supplies, discrete clocks and externally supplied edge states. It uses exported mux connections and abstracts supervisors, RC networks, reset and DFF behaviour. Injected charge permission represents a hypothetical enabled circuit. A stuck-high PE3 can leave the UART enabled. Manual authority must still be independently maintained by the FC. No declaration of electrical, firmware or manufacturing readiness.
