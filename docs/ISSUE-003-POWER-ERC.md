# Issue #3: Rev B0 power and ERC work

Status at 11 December 2026: **unfinished engineering prototype; fabrication,
purchasing and flight remain blocked**. This change is scoped to
[issue #3](https://github.com/jamesoneill/the1darkj-aio-flightcontroller/issues/3).
It does not complete the AI supply sequencer or demonstrate a working board.

## Implemented changes

| Change | Reason and scope |
|---|---|
| Add fitted R1301, 10 kΩ 1%, between AI_BOOT0 and GND | U1301 B2 previously had only a label. The resistor now supplies a physical default-low bias. The candidate is RC0402FR-0710KL in the existing 0402 footprint. |
| Ground unused N657 VDDCSI and VDDA18CSI | The parallel camera interface remains selected and the MIPI CSI signal balls remain explicitly unconnected. AN5967 Rev 7 Table 5 permits this supply treatment for unused CSI. |
| Represent H1 as the checked VLXSMPS output and H2/H3 as equivalent passive pads | These three pads belong to one internal switch node. All remain connected to AI_SMPS_SW; PCB copper must still connect all three. |
| Make the nonphysical sensor IF1 boundary electrically passive in the consolidated project | A diagram boundary cannot power rails or supply signals. The original subsection is retained unchanged. A separate B0_Interfaces library keeps the corrected consolidated definition reproducible. |
| Remove consolidated FC #FLG01 and #FLG04 with their isolated stubs | U610 supplies +3V3_FC; #FLG602 already declares the external ground return. The standalone FC flags remain in the historical subsection. Analogue filtered-rail flags are preserved. |
| Write portable relative paths from the assembly generator | Regeneration on Windows retains KIPRJMOD paths and forward slashes in KiCad tables and inventory. No local absolute library paths are introduced. |

The boundary overlay fails if IF1 becomes a fitted component or the expected
flag stub changes topology. It adds no power flags, net connections or ERC
exclusions. All physical sensors, their net names and their wires are retained.
The inventory and static assembly report are regenerated because adding R1301
changes the fitted count to 501 and the on-board count to 533. This is still an
unapproved candidate inventory. Removing two nonphysical flags changes the total
symbol count from 540 to 539.

## Manufacturer sources and limits

- [ST AN5967 Rev 7, November 2026](https://www.st.com/resource/en/application_note/an5967-getting-started-with-hardware-development-for-stm32n6-mcus-stmicroelectronics.pdf): section 3.4/Table 5 covers unused CSI supplies/signals; section 10/Table 10 covers BOOT0/BOOT1 selection. Grounding unused CSI is the selected permitted option, without a claimed measured energy saving.
- [ST DS14791 Rev 11, September 2026](https://www.st.com/resource/en/datasheet/stm32n657i0.pdf): section 3.6 describes reset-latched boot selection; Table 18 identifies VFBGA142 B2 as BOOT0, P13/PA6 as BOOT1 and DCMIPP_PIXCLK, and H1/H2/H3 as VLXSMPS. Duplicate pad treatment changes the schematic model, not the physical pad connection requirement.
- [TI LM66100 SLVSEZ8A](https://www.ti.com/lit/ds/symlink/lm66100.pdf): section 5 explicitly requires unused ST to be grounded. Its two open-drain-to-ground ERC conflicts are retained for independent electrical review, with no suppression or incorrect pin retyping.

R1301 is a bias candidate, not a complete boot circuit. PA6/BOOT1 currently
shares CAM_PCLK. The reset-time decoder clock state, permitted ROM boot path,
external flash mapping, boot image and programming/recovery path still need
verification. The change does not program OTP or claim successful boot.

## Fresh checks

Baseline: integration commit `532f879f7d58da1a831ba4c8ba548c7789764eaf`.
Python 3.11.5 and native KiCad CLI 10.0.8 were used on Windows. The CLI issued
registry warnings but completed the checks and produced JSON reports.

| Check | Result |
|---|---|
| Native ERC before change on this host | Exit 5; 24 errors, 1,069 warnings |
| Native ERC after change on this host | Exit 5; 16 errors, 1,070 warnings |
| N657 ball, topology, boot-bias and SMPS regression | 10 tests passed |
| Boundary overlay and preservation regression | 4 tests passed |
| Exact historical sheet and pad migration regression | 4 tests passed |
| Required A8 regression | Blocked at the GCC invocation: this Windows host has no gcc executable; full host regression must run in Linux CI |
| Integration release guardrails | Passed; purchasing hold stays active |
| Production release gate | Exit 2; production evidence manifest missing |

The warning counts differ from the older Linux import report. This table
compares fresh runs on the same host; it does not overwrite historical evidence.
The derived [ERC delta](../validation/issue-003/erc-delta.json) preserves the
native error descriptions and report hashes. Raw temporary reports are not
committed; re-run the native command to inspect all warnings.

Run from the repository root with Python and kicad-cli on PATH:

```bash
python3 integrated/generate_n657_breakout.py
python3 hardware/assemble_rev_b0.py
python3 -m unittest discover -s validation -p test_n657_bga.py -v
python3 -m unittest discover -s validation -p test_erc_boundary_overlay.py -v
python3 -m unittest discover -s validation -p test_power_review003.py -v
kicad-cli sch erc --exit-code-violations --format json -o /tmp/b0-erc.json hardware/rev-b0/the1darkj-whoop-aio.kicad_sch
python3 scripts/release_gate.py --phase integration
python3 scripts/release_gate.py --phase production
```

The power-only placement study was regenerated with unchanged footprint poses
and land geometry. Only U1301 P8 and R7 pad nets change, both to GND; removing
the unused review net reduces its named-net count to 161. R1301 remains
unplaced: the 158 placed electrical footprints now leave 375 on-board symbols
unplaced. This update does not repair any routing or placement clearance.

Historical regression expectations apply the reviewed static patch in
`validation/fixtures/issue003-schematic.json` only to the old expected versions
of sheets 03, 04 and 13. The exact two-pad migration is likewise applied only to
old expected pad maps. All other historical bytes, pads and placements continue
to compare strictly; no whole-sheet exemption was added. The power migration
helpers are independent of the layout lane's placement repairs.

## Remaining work and completion evidence

| Next milestone | Evidence required before closure |
|---|---|
| Resolve 14 undriven power checks | Trace each camera/decoder, ESC, GNSS, N657 and control-reservoir rail to its actual source through filters/switches. Check source ratings, sequencing and complete connections. Add downstream drive declarations only after those circuits are verified. |
| Review the two grounded LM66100 ST findings | Independent confirmation against TI section 5 and actual package/pin mapping; retain visible ERC findings until a documented disposition is approved. |
| Prove N657 boot and recovery | Establish BOOT1 reset-level control without camera-clock contention; prove compatible ROM/flash/bootloader mapping and programming access; record an exact target build and physical bring-up evidence. |
| Qualify power and isolation | Model and then measure rail startup, shutdown, inrush, thermal behaviour, brownout and AI-off pin isolation. Pilot ELRS, FC and video must remain independent. |
| Complete PCB | Qualify missing/draft footprints, place all remaining components and route the full board; pass native parity/ERC/DRC with independent review. |

Mass impact is one added 0402 resistor per board, four for the planned units;
component mass is unmeasured. A low BOOT0 has no intentional supply-to-ground
resistor path; if externally driven high, the candidate 10 kΩ draws about
0.33 mA at 3.3 V. No board/endurance improvement is claimed. All BGA escape,
regulator capacity, camera isolation and physical tests remain release gates.

## Flight gyro supply

The integrated gyro supply now comes from the same regulated rail as the flight MCU. U610 (TPS63802DLAR) has VIN and EN on VBAT. With the nominal 500 mV feedback reference and the fitted 511 kΩ / 91 kΩ divider, its setpoint is 3.308 V. U102 VDDIO pin 5 and VDD pin 8, their 10 nF and 100 nF / 2.2 µF bypasses, and the 47 kΩ chip-select pull-up all connect to U610 VOUT pin 6. The rail is independent of the AI controls. No new components are required. TDK specifies 1.71–3.6 V for both rails. Measure the voltage, ripple and startup under battery sag and motor and AI load steps on the first article. [TDK ICM-42688-P, §§3.4 and 4.2](https://product.tdk.com/system/files/dam/doc/product/sensor/mortion-inertial/imu/data_sheet/ds-000347-icm-42688-p-v1.6.pdf#page=21) · [TI TPS63802, electrical characteristics and output setting](https://www.ti.com/lit/ds/symlink/tps63802.pdf)

At the previous integration revision the six terminals shared an isolated rail, and its standalone power flag masked the missing source in ERC. The assembly generator removes that flag and its stub. The native wiring audit verifies the physical driver, fitted divider, both gyro power inputs, the bypass capacitors and their returns. The separate analogue supply to U101 VDDA still passes through R101. Native ERC retains ten independent errors. The corrected routing study reports one additional open for the real supply connection. The PCB needs local low-inductance bypass loops and a connection back to the FC regulator.
