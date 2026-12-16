# Nuron B0.3 — recovered source and fresh engineering checks

15 December 2026 · the1DarkJ Nuron AIO Whoop · **DO NOT FABRICATE OR FLASH**

The compatible historical software is recovered and independently reviewed. Source commit `3ebf4bc502ba97e0eb8383b0fe3476cefc4204ec` has tree `980189f9fab92d1e67c929675e14104a97fdf567`, exactly matching the saved B0.3 comparison. Earlier handovers sometimes called that tree a commit; it is a tree identifier. This is a source recovery milestone, not B0.3 fabrication approval.

## Source preservation

The canonical Library archive `Nuron-B03-Followup-DO-NOT-FABRICATE.zip` had SHA-256 `4cd3b1eda12ca3ab84d0756e9a7ccff6e647c094cb4a0180568e23746f44d4e4`. Its 698 listed file hashes, 33 bundle heads, Git object integrity and 22 patch-parent comparisons passed. No earlier source was overwritten.

The working branch is `agent/integration/8-b03-recovery`, based on integration `89fda76c41a96b7b2acd956c9f39bcdcfb1c56fb`. Main remained `311aea455420c10c7ccf360f44748025b1852a61` when this candidate was prepared. Final main merges remain owner-controlled.

| Preserved ancestry | Content |
|---|---|
| PRs 22–26, merge `2f184666408cb2217099d02b7d3bb993478686e3` | Flight diagnostics, Studio/SDK, schematic-grid corrections, external return-path replay scripts and repeatable RF build support. Its tree exactly equals historical snapshot `9adb418`. |
| `1f8386a`, `7ede4fc`, `2fee6d2`, `04f5436` | Compatible pilot-video split, decoder controls, clock gate and isolated HDI escape study. |
| `2743a95`, `6e32531`, `36e203e`, `ff543b6`, `2289d70`, `7a7a78e` | Sensor diagnostics, synthetic N657 vision, RF integrity, Bluejay reference assembly, workshop and BT.656 capture diagnostics. |

The local reconciliation and canonical bundle retain original commits as ancestors. The only overlapping host-test insertions retain both sensor and capture tests, as verified by the saved composition scripts and exact final-tree comparison. Independent review checked the final source and the added history; private 48 mm input/output boards are not included. Attribution and upstream firmware licences remain intact.

Command-line publication was unavailable because Git could not obtain a GitHub username. The authenticated GitHub connector provides a separate publication route: import the exactly reviewed tree, retain the original five public PR heads as commit parents, then add the reviewed status/CI follow-up. Such API-created import commits have new identifiers; they must not be described as the original recovered commits. The original recovered branch ancestry remains in the canonical bundle. Publication is complete only when the remote tree and PR are read back successfully.

## Fresh execution

Actual recovery, software, power and independent-review agents worked in separate checkouts. The software runs used the exact recovered tree, Python 3.12.16, Node 24.24.0, GCC/G++ 14.2.0 and native KiCad 10.0.8.

| Executed check | Result and limit |
|---|---|
| Python validation | 184 tests passed. |
| Independent safety/native mutation checks | 39 targeted tests passed; integration gate passed; production gate blocked as intended. |
| Receiver and SDK | Native C, WebAssembly and JavaScript comparisons passed; C/C++/Python policy tests retained the 45 ms deadline. |
| Workshop | 18 recordings and 39,600 simulated ticks generated and checked. |
| Portable Studio | SHA-256 `00c6b5f63ae50c6f88582b8773bdf086538dc25cc2b67910bd5cc6269947a0ed` reproduced. |
| ARM target diagnostics | Two clean builds reproduced all three recorded ELF hashes, with linked-symbol, PB8-mask and executable-memory mutation checks. These do not qualify installation. |
| Bluejay references | Four configurations assembled twice; every occupied address/byte matched the pinned upstream images. No board PWM/deadtime setting is selected. |
| Native schematic-grid comparison | All 469 nets and 1,695 endpoint records match integration for PR24; 16 ERC errors, 607 warnings and four ignored checks remain on that bounded public snapshot. |
| Fabrication report | Report generation succeeded, but `safe_to_export_fab_files` remains false with ten blockers. |

The default A8 regression failed because LeakSanitizer cannot run under this host's ptrace environment. The documented rerun with `ASAN_OPTIONS=detect_leaks=0` passed A8/B0 with address and undefined-behaviour sanitizers still enabled. Both logs are preserved; leak detection was not validated. CI policy was not relaxed.

The local Chromium wrapper lacked its browser binary and the official browser download was denied by the execution platform. No alternate download route was attempted. The workshop workflow now invokes the existing replay, board-explorer and pilot-takeover tests against the GitHub runner's installed Chrome. Browser execution is pending until that workflow actually passes; a missing browser fails the job.

The fresh ELRS rebuild also reached an external dependency hold: the official PlatformIO-selected compiler mirror returned HTTP 403. The installer was interrupted; no compiler, mirror or version substitution was attempted. The source/profile/MAVLink pins and host integrity checks pass, but a current two-build target replay requires the five tool packages pinned by `rf/build019.py` and the four library directories whose hashes are in `rf/offline019.lock.json`. A trusted pre-provisioned cache is the documented route to finish that test.

The source review and compact build evidence are in [validation/b03-recovery](../validation/b03-recovery/). The full recovery and test logs are staged locally for the canonical Library checkpoint; its upload must be verified before claiming durable Library storage. Exact build commands and dependency pins are in [firmware/targets/README.md](../firmware/targets/README.md), [esc/bluejay018/README.md](../esc/bluejay018/README.md), [rf/NURON-RX-19.md](../rf/NURON-RX-19.md) and [simulator/sdk/WORKSHOP.md](../simulator/sdk/WORKSHOP.md).

## Hardware boundary and next work

The later power sequencer and routed PCB alternatives are separate studies. They are not silently substituted for the board in this source candidate. A new sequencer correction on `agent/power/15-b03-retain-armed-reset` retains the armed-fault reset after a supply grant is revoked. Its independent review, native checks and remaining timing limits are tracked on that branch.

The saved later PCB study reports 354 segments, 78 vias, 292 unrouted items, 47 clearance errors, 217 parity findings and only 180 of 501 baseline fitted sites. Those historical numbers do not describe a complete assembly or a fresh DRC pass on this source candidate. The separate sequencer study has additional parts that have not been placed on that board.

The earliest electrical holds are AI sequencing/CTRL survival, minimum reset timing, bounded rail hold-up and power-off isolation. The saved 1 W example provides only 0.421 ms of MAIN hold-up against 0.478 ms of secondary decay before control delay. No fabricated load assumption closes that deficit. ESC neutral/comparator wiring, complete qualified footprints/BOM, placement, radio/return-path routing and native whole-board ERC/DRC remain unresolved.

No full 40 × 40 mm fit, mass, endurance, printed-frame strength, RF performance or thermal result has been demonstrated. The target remains 1.5-inch props, 1102 motors, a matched 1S2P Li-ion pack, corner-forward frame and the frozen sensor set. Physical work starts only after a separate independent pre-fabrication approval and the owner's four-board order. This source candidate grants no purchasing, assembly, flashing or flight approval.
