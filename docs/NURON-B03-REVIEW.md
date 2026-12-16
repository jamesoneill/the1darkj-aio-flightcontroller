# Nuron B0.3 · Source review, 16 December 2026

**Unfinished prototype. Ten pre-fabrication blockers. All four units held.** [Jamie controls the final source merge](https://github.com/jamesoneill/the1darkj-aio-flightcontroller/pull/29). Independent reviews apply to the engineering changes only. They grant no hardware approval.

## Review inputs

Original integration was `cffc31f402eca764ccda44431bfea0e465681f7d`, tree `da492487499d647bbf04e21e84b9aa4f638da15c`, including #27, #31, #30, #28 and #32. The r3 handover predates this baseline. Reviewed source through #42 is `9081fd18f4266718880455082fe2de1518a4dd6c`, tree `d29f099265e10ffa2c0173ddf1d0f83ed3daae19`. Use the **integration push** that changes this document for the combined results. Each scoped job checks out that commit. PR runs may have a different synthetic merge commit.

| Input | Authority and checks |
|---|---|
| Electrical | [Root](../hardware/rev-b0/the1darkj-whoop-aio.kicad_sch) plus 30 linked sheets, exported together with KiCad 10.0.8. The 463 nets have 1,695 endpoints. SHA-256 of sorted net/ref/pin triples is `d1d6a7c73ea116f721db241306e09db6357314c382843b2d2a1cd702d1f27f7b`. XML bytes include export metadata. |
| Parts | [Inventory](../manufacturing/b0-component-inventory-DRAFT.csv) against the fresh XML. All 533 sites match values, footprint strings and DNP state. 501 carry the fitted flag, 24 are DNP and the remaining eight are J501, J601 and TP101–106. |
| Firmware | [Pilot allocation](../firmware/pilot015/pin-resource-allocation.csv), [native checks](../firmware/targets/wiring.py), [receiver contract](../rf/INTERFACE019.md) and [Bluejay comparisons](../esc/bluejay018/README.md). AnyLeaf remains pinned to `7302cdf9603394e0e5582ab852437479b31553e1`. |
| Board | Only `hardware/rev-b0/the1darkj-whoop-aio.kicad_pcb` is authoritative. It is absent. Keep the [40 mm fit study](../mechanical/corner017/README.md), [HDI](NURON-HDI-16.md), clock, placement and [48 mm return experiment](../mechanical/nuron_returns/README.md) separate. Never sum their coverage. |

## Failure register

[Native supply tracing](../integrated/revb0/rails015/README.md) identifies 14 supply findings serving 24 input pins. Both the baseline and follow-up reported ERC exit 5 with 16 errors, 424 warnings and four ignored checks. The historical pre-fab status file predates this review. Inspect the generated report and its raw markers.

| Finding | Disposition |
|---|---|
| U301.4, U1101.B1, U701.4–U704.4, U2601.1 | Passive paths exist through filters, links or the CTRL feed. Confirm source validity, startup, droop and current limits before asserting driven rails. |
| U303.4/.32/.20, U1301.F1/.J1/.K4/.M5 | Seven missing active controls affect supply paths. Close the request, isolation, sequencing, discharge and reset interfaces before routing. |
| U2001.5 and U2601.5 against #FLG602.1 | [TI LM66100 pin table, p. 3](https://www.ti.com/lit/ds/symlink/lm66100.pdf) directs unused ST to ground. These two open-collector conflicts have an electrical explanation. Leave both visible pending approved ERC treatment. |
| 346 off-grid endpoints, 67 footprint links, nine isolated labels and two pin warnings | All open. Require net identity before and after grid repair, resolve links against the actual packages and check every label and pin direction. The evidence groups warnings by sheet and type. |
| Ignored ERC | Review single global labels, four-way junctions, simulation models and footprint filters with checks enabled. No waiver granted. |
| Frame fallback DRC, exit 5 | Four library issues, four text-height warnings and one unmirrored back-layer text warning. Ignored courtyard, via centring, tuning, footprint filter and type checks remain open. KiCad failed to fetch a parity netlist. The empty parity list cannot establish a match. |
| Separate HDI DRC, exit 5 | 57 errors and 405 opens versus 407 opens on the clock input. Parity reports 199 missing footprints, 14 symbol mismatches and four extras. The fitted inventory comparison has another denominator. Only 161 of 501 fitted sites are present, leaving 340 absent including 140 of 152 ESC entries. The slash escape at U1301.M15 affects an unconnected name. |

## Decisions before a layout freeze

1. **Power (#3, #15).** Keep R3101 DNP in the [inhibited study](../integrated/revb0/rails015/B03.md). Under the stated 1 W, 3.0–2.8 V screen, the historical 6.8 Ω example takes 478.031 µs against 421.272 µs available. With 50 µs illustrative control delay the margin is −106.760 µs. The direct AUX18 model with R2801 at 33 Ω gives 1,216.979 µs to 0.6 V and −845.708 µs margin. Determine maximum load, earliest CTRL loss and hardware cutoff independently. The original RC clock edge exceeds the [Nexperia input transition limit](https://assets.nexperia.com/documents/data-sheet/74LVC1G74.pdf). The isolated two-buffer experiment still needs slew, skew and recovery validation. No promotion.
2. **Pilot (#15, #18).** [Boundary evidence](../integrated/revb0/boundary015/README.md) covers ten mixed nets and 15 AI battery taps. AI_DISCHARGE_REQUEST is the eighth unowned control beyond the supply checks. AI_NRST terminates at U1301.C2. AI_EN shares FC PB2/BOOT1 with R104. Keep Q620, R623 and R624 DNP. Check shared battery and returns, translated signals, pull-ups and the buffer through every power state. A terminated VTX could put another 75 Ω across R303. Confirm actual camera and VTX impedances.
3. **Firmware (#5, #18).** Resolve P13 boot versus camera clock, OTP, VDDIO3, reset, flash placement and address mode after watchdog reset. A 24-bit read addresses 16 MiB of the 32 MiB memory. [Winbond](https://www.winbond.com/hq/product/code-storage-flash/qspi-nor/w25q-jv/?__locale=en&partNo=W25Q256JVEIQ) lists U321, SON-8 8 × 6 mm, as NRND. Its footprint is blank. The [N657 queue](../firmware/targets/n657/CAPTURE.md) tests serialized ownership. Real DMA/cache handoff, sync and memory boot remain unproven. [AT32 diagnostics](../firmware/targets/AT32-REVIEW.md) separate resource comparison from motor-disabled sensor handling. Confirm simultaneous timing, IMU orientation and calibration.
4. **ESC (#6).** At illustrative ±1% tolerance the divider crosses at 0.969768–1.031174 VBAT versus 0.476578–0.524998 in the separate three-arm study. Resolve neutral sensing, DShot levels, drive polarity, comparator delay and gate non-overlap before choosing a Bluejay configuration. Four paired ROM comparisons cannot select dead time.
5. **RF and GNSS (#4, #19).** [Espressif](https://documentation.espressif.com/0a-esp8285_datasheet_en.pdf) marks both ESP8285 variants NRND. Confirm an order code or authorise a component review. The direct reset tie and 10 kΩ/1 µF enable network lack demonstrated margin. Ideal 25–75% rise is 10.99 ms versus a provisional 2 ms screen. Verify applicability of Table 5-2, SE2431L input levels, calibration, stack-dependent matching, external GNSS antenna placement and coexistence.
6. **Components (#16).** The [per-reference comparison](../manufacturing/qualification016/README.md) has 222 empty candidate fields, 99 values or placeholders, 31 pad labels and 149 unverified code strings. Zero approved. C324, C325, L670, R324–326, U302, U321 and Y301 have no assigned footprint. Another 65 lack a local path, comprising 56 missing geometries and nine labelled draft. The remaining 427 comprise 397 unapproved and 30 draft geometries. Review U304 against the newer clock design. [Artery QFN48](https://www.arterychip.com/download/DS/DS_AT32F435_437_V2.12_EN.pdf#page=34) identifies U101.49 as EPAD. [ST Table 1](https://www.st.com/resource/en/datasheet/ld39020.pdf#page=3) requires thermal pad U1701.5 to connect to ground. Confirm actual copper, mask and stencil.
7. **Fit (#17).** The 40 mm study has FRONT arrows 45° clockwise from H1. Resolve the orientation and obtain approved [stack, laser and mask limits](../integrated/revb0/hdi016/PROCESS.md). Confirm the 1102 variant, 38.1 mm propeller hub, fasteners, matched 1S2P pack, lens stack, fields of view, antenna and harness envelopes. Preserve the 40 × 40 mm target and black/white/gold the1darkj finish. Mass and battery Wh per flight remain unknown. Include board, receiver, antennas, VTX, optics, wiring, frame, motors, props and pack. No measured change or endurance saving.

## Ten pre-fabrication blockers

| Gate | Required evidence |
|---|---|
| Board, placement and routing (3) | Authoritative electrical PCB, all required sites, complete connectivity and return paths. |
| Parts (2) | Qualified footprints and an independently reviewed orderable BOM with sources. |
| Firmware (3) | Exact Betaflight configuration, four board-specific build outputs and a verified manifest. |
| Native and independent review (2) | Passing all-severity ERC and electrical DRC with real parity, warning disposition and independent approval of the same manifest. |

## Combined run

The [review workflow](../.github/workflows/nuron-review.yml) captures the commit, tree, design hashes, regression log, native JSON, XML and endpoint digest. Use the integration push for this document. Inspect the report even on exit zero. The three compiler-host XML skips rerun in the pinned container. Production exit 2 for a missing manifest is a normal refusal. A traceback is a job failure.

- [Power](../.github/workflows/nuron-power.yml), [pilot isolation](../.github/workflows/nuron-boundary.yml), [components](../.github/workflows/nuron-parts.yml) and [fit](../.github/workflows/nuron-fit.yml) retain separate artifacts. Private Study-548 requires PCB SHA-256 `e865c1721ad95750be19c144dffecf9cd8e6263c6209e90de5b45435c2a5fec3` plus native copper017 reports outside the checkout. This input was unavailable. Keep it out of the public repository.
- [AT32 and N657](../.github/workflows/nuron-targets.yml), [ELRS](../.github/workflows/nuron-rx.yml), [Bluejay](../.github/workflows/nuron-esc.yml) and [Studio](../.github/workflows/nuron-workshop.yml) record commands and versions. Only the motor-null and synthetic RAM ELFs are retained for diagnostic review. Receiver and ESC comparisons retain reports and digests.

Use the [blank propeller-off P1-001 checklist](../manufacturing/handoff/P1-001-first-article.md) only after separate authorisation. Hold P1-002 through P1-004 until independent first-article disposition. No physical results, orders, fabrication files or hardware approvals accompany this source.
