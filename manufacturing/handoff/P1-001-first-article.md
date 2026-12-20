# Nuron B0.3 · P1-001 first-article review

**HOLD. Unfinished prototype. Propellers removed throughout.** This blank planning sheet grants no authority to fabricate, assemble, energise, flash, transmit, test motors or fly. It is outside production evidence. Source review may continue while every result is blank. A future bench campaign needs separate approval and a qualified operator.

## Identity and prerequisites

| Record | Enter only at the authorised review |
|---|---|
| Unit, revision, assembly variant and deviations | |
| Git commit and tree, design manifest SHA-256 | |
| Board, stack-up, placement, fitted BOM, DNP list, outline, pin-map and XML digests | |
| Four target configurations and binary hashes, toolchains and licences | |
| Fixture, approved risk controls, probe loading, limits document, instrument IDs and calibration dates | |
| Operator, witness, UTC, conditions and raw trace directory with SHA-256 manifest | |

Do not start if a required value, tolerance, independent approval or calibrated instrument is missing. Record the most adverse value, uncertainty, units, trace ID and pass/fail in each row. Require the **whole uncertainty interval** inside its agreed limits. Stop at the first failure, unexpected heat, current limit, reset, signal loss or uncommanded output. Isolate using the separately approved bench procedure. Keep the failure record and require corrective review before any retry.

## Readiness before any powered work

| Check | Acceptance limit and evidence required | Observed / trace | Verdict |
|---|---|---|---|
| 01 · Design identity #7 | One signed revision. Matched electrical PCB, 30 sheets, BOM, firmware and outline. Pinned all-severity KiCad 10.0.8 ERC/DRC, zero errors, opens, parity differences, excluded or ignored checks. Every warning independently dispositioned. Mechanical fallback fails. | | |
| 02 · Parts and fit #16/#17 | Zero unexplained substitutions, DNP violations or assembly defects. Verify fitted package, pad numbering, exposed pads, BGA joints, orientation, SWD access and connector polarity. H1 and FRONT agree, 40 × 40 mm target or written exception. No intrusion into the tolerance-expanded 38.1 mm swept volumes, fasteners, optical cones or antenna keep-outs in the dimensional inspection. | | |
| 03 · Unpowered paths #3/#15 | Continuity matches the approved netlist. Zero unexpected shorts. Resistance and leakage within signed fixture limits at all rails and adjacent pads. PB8 isolated from VIDEO_EN. Q620, R623 and R624 absent. No #28 activation or fitted R3101. | | |
| 04 · Numerical limits #3–#6 | Attach signed min/max for each rail and ramp, reverse injection, current trip and inrush, temperatures, supply sag/load corners, clock and reset widths, CRSF loss/response and failsafe latency, video level, RF path and gate drive. Unknown limits are a stop. Existing diagnostic and reference builds are ineligible. | | |

## Future bench observations after separate authorisation

| Check | Acceptance limit and evidence required | Observed / trace | Verdict |
|---|---|---|---|
| 05 · Power #3 | At every approved 1S corner record battery, FC, video, ELRS, GNSS and AI rails, current, ripple, overshoot, CTRL, HOLD, reset and clocks on a common timebase. Meet row 04 throughout with zero out-of-order edges, boot loops or unintended enable pulses. | | |
| 06 · Shutdown #15 | Minimum usable hold-up minus **maximum** detection, isolation, control, discharge and uncertainty must be strictly positive. CTRL stays valid until the last required edge, including early HOLD release and repeated brownouts. No bus-dependent emergency path. The historical 421.27 µs versus 478.03 µs example already fails by 56.76 µs before control delay. It does not size the installed circuit. | | |
| 07 · Pilot #15/#18 | Compare AI off, cold start, stalled heartbeat high/low, reset, rail loss and held bus with the AI-isolated baseline. No unintended arm, output pulses while inhibited, FC resets, back-power beyond approved pin limits, lost pilot video/sync or additional missed RC frames. Manual takeover and radio-loss failsafe meet row 04 without AI. Record both RC and video traces. | | |
| 08 · Advisory link #18 | No accepted CRC errors, repeat advice, stale frames older than 100,000 µs or advice during disarm, manual control or radio loss. Repeat at sequence and timestamp wrap and across AI reset. Log the first invalid frame and control response. This age is a software rejection ceiling, never a failsafe latency budget. | | |
| 09 · Receiver #4/#19 | Verify applicable part revision and boot straps before accepting these provisional ESP8285 Table 5-2 screens. VDD33 rise 10–2,000 µs, EXT_RSTB and CHIP_EN rise each ≤2 ms, reset high ≥0.1 ms after VDD33 and enable high ≥0.1 ms after reset. Current direct reset tie and nominal 10 kΩ/1 µF enable network lack demonstrated margin. Confirm calibrated PA control thresholds, both UART directions at configured 420,000 baud, recovery and loss detection. | | |
| 10 · RF/GNSS #4 | Approved conducted setup, matching and external antenna placement records required. Attach calibrated sensitivity, emissions, rail noise and GNSS fix/C/N₀ comparison with VTX, receiver and AI activity. Meet signed region, interference, dropout and navigation limits. No transmission authorised by this form. | | |
| 11 · Video #15 | Verify full terminated and unterminated loading matrix against approved camera/VTX levels and sync limits. Check PDN high, cold settle ≥20 ms, RESETB low per 2 ms design pulse (TI minimum 500 ns), then ≥200 µs quiet before I²C. ID 0x5150 at 0x5c and expected register readback. No capture or sync claim from ACK alone. | | |
| 12 · Flight and sensing #5/#18 | MCU boot, IMU axes, concurrent timer/interrupt/DMA ownership and worst-case jitter meet signed timing budgets. Zero overruns or unhandled vectors. PMW3901 SPI ≤2 MHz. VL53L1X I²C ≤400 kHz at 0x29. Only raw status 9 and non-sentinel range may report. Reject stale observations beyond 50 ms, verify the 250 ms state timeout. No fitted front head assumed. | | |
| 13 · N657 #15/#18 | Verified boot mode, reset/strap timing, I/O voltage, flash ID, mapping, memory integrity and range ownership. Compare real lines/frames with a known pattern. Zero stale, partially written or silently overwritten buffers under overload, reset and cache maintenance. Require independent pilot control during all faults. | | |
| 14 · ESC #6 | Four channel identities, neutral crossover, comparator order, active polarities, dead time, blanking, DShot and fail-silent response within signed limits. Zero shoot-through, startup drive glitches or uninhibited diagnostic output. No live motor procedure is approved. | | |
| 15 · Mass and energy #17 | Reconcile scale total and item sum within combined uncertainty for board, receiver, optics, antennas, VTX, wiring, frame, hardware, four 1102 motors, propeller set weighed separately and matched 1S2P pack. Report battery-terminal Wh by integrating V × I over seconds divided by 3,600 for a named duty cycle. No double-counting regulators. Bench energy cannot establish flight energy or endurance. | | |

## Disposition

| Independent review | Name / UTC / link |
|---|---|
| P1-001 failures and corrective actions | |
| P1-001 independent first-article disposition | |
| Owner decision and approved revision for any repeat units | |

**P1-002, P1-003 and P1-004 remain held individually.** Each needs separate authorisation after P1-001 review and its own measurements. No copied results. Any hardware or target change reopens affected checks.

## Traceability

- [TI TVP5150AM1, power-up timing](https://www.ti.com/lit/ds/symlink/tvp5150am1.pdf) and [decoder contract](../../docs/NURON-DECODER-15.md). The longer reset pulse is a design choice.
- [Espressif ESP8285, Tables 5-1 and 5-2](https://documentation.espressif.com/0a-esp8285_datasheet_en.pdf). The timing table itself names ESP8266EX. Confirm applicability to the selected order code.
- [ST VL53L1X, Table 7](https://www.st.com/resource/en/datasheet/vl53l1x.pdf), [sensor driver limits and PixArt references](../../firmware/targets/down/README.md), [advisory checks](../../firmware/ai_link.c) and [age constant](../../firmware/ai_link.h).
- [Pilot split](../../docs/NURON-PILOT-15.md), [inhibited sequencing study](../../integrated/revb0/sequence015/), [ESC comparison only](../../esc/bluejay018/README.md) and [geometric inputs](../../mechanical/corner017/README.md).
