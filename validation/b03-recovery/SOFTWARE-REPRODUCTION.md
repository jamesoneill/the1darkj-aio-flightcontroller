# the1DarkJ Nuron B0.3 software reproduction

15 December 2026 · independent software execution lane

The recovered diagnostic software, simulator and SDK were executed from the exact historical comparison tree. The three ARM diagnostic images and the four Bluejay reference assemblies reproduce their recorded hashes. These are off-board engineering checks. They do not approve hardware, fabrication, installation or flight.

## Source under test

- Canonical recovery coordinator: `agent/integration/8-b03-delta`, commit `459e0be7395d9d56c1b2fc00aa0be2f12f49f95b`.
- Independently ran its `validation/b03delta/compose.py` into a new disposable clone.
- Resulting Git tree: `980189f9fab92d1e67c929675e14104a97fdf567`. This identifier is a **tree**, not a commit.
- Temporary local review commit: `41844a5`, branch `agent/flight/18-b03-software-replay`. It captures the historical composition for testing; it is not a release merge.
- The comparison retains the older baseline hardware and cannot combine the separate newer PCB and inhibited sequencer alternatives into an approved assembly.
- No intentionally changed software was needed for the passing runs. Generated regression reports and library-table additions were saved as `b03-regression-generated-output.diff` and restored afterwards.

The source contracts in `AGENTS.md`, `docs/WORKSTREAMS.md`, `agents/03-flight-and-sensing.md` and `agents/05-validation.md` were read before work. The extracted `START-HERE.md`, follow-up handover, composition scripts and current target/SDK guides supplied the reproduction commands.

## Executed checks

| Check | Observed result | Evidence |
|---|---|---|
| Public PR23 baseline | Core receiver and C/C++/Python SDK tests passed; portable HTML hash reproduced | `pr23-core.log`, `pr23-sdk.log`, `pr23-build.log` |
| Recovered core receiver | Native C, WebAssembly and JavaScript comparisons passed | `b03-core.log` |
| Recovered simulator and SDK | Scene, clipping, 128 C/Wasm vision crops, trusted C/C++/Python policies and malformed/hanging policy checks passed | `b03-sdk.log` |
| Workshop | All 18 recordings, 39,600 fixed simulation ticks, generated and checked | `b03-workshop.log`, `b03-exercises/report.json` |
| Portable Studio build | Exact saved B0.3 HTML SHA-256 reproduced | `b03-studio-build.log` |
| Host firmware and native endpoints | Sensor acquisition, arm inhibition, rollover, BT.656 pairs/crops and native wiring fault tests passed | `b03-target-host.log`, `b03-native.xml` |
| Python regression | 184 tests passed; the pre-existing resource warning remains visible | `b03-unittest.log` |
| A8 and B0 combined regression | Passed with host LeakSanitizer disabled after the default run failed under ptrace | `b03-a8.log`, `b03-a8-host-no-lsan.log`, `b03-combined-host-no-lsan.log` |
| ARM reproduction | Two fresh builds of all three images passed; verifier passed linked-symbol, PB8-mask and executable-memory mutation tests | `b03-arm-run1.log`, `b03-arm-run2.log`, `b03-elf-audit.json` |
| Bluejay reference assembly | Four settings assembled twice; all occupied addresses and bytes matched pinned upstream references | `b03-bluejay-build.json`, `b03-bluejay-topology.json`, `b03-bluejay-hex-host.log` |
| RF host checks and source lock | Host replay/integrity checks passed; exact ELRS/profile commits and fresh native endpoint target lock matched | `b03-rf-replay-host.log`, `b03-rf-integrity-host.log`, `b03-elrs-target.json` |
| ELRS target rebuild | Blocked while provisioning the required Xtensa compiler; the official PlatformIO-selected package mirror returned HTTP 403 | `elrs-platformio-core-fetch.log`, `software-replay-summary.json` |
| Production gate | Exit 2, as required with missing production evidence | `b03-production-gate.log` |
| Pre-fabrication audit | Report command exit 0 means report generation succeeded; `safe_to_export_fab_files` remains false with ten blockers | `b03-pre-fab.json`, `b03-native-gate-reports/` |

The SDK startup allowance remains 400 ms and the subsequent policy reply limit remains 45 ms. No deadline was relaxed. Simulation does not provide hardware authority. The firmware still inhibits the calibrated estimator; `fc-resources` contains motor symbols and is a link comparison only. Do not flash any of these images.

## Reproduced hashes

| Artifact | SHA-256 |
|---|---|
| `fc-null.elf` | `b19cffca837c3ff75091353be50e7faa9131228338d1b359590e2d761aa31d82` |
| `fc-resources.elf` | `40a5589f885451ebe883d90644dda347a49fd6b99fafaf2e9a51e5ee3fb502de` |
| `n657-ram.elf` | `52ff966a58aca32405184208510eb9ae16badbffccab40db968943ea6ecc3d18` |
| `Nuron-Studio-B03-Preview.html` | `00c6b5f63ae50c6f88582b8773bdf086538dc25cc2b67910bd5cc6269947a0ed` |
| Bluejay `5_24`, ordered address/byte map | `1cde4ed1ec80159efd627ef5dfa7b2937b5e8be319c1ba2c9650bfe60b50b911` |
| Bluejay `10_48`, ordered address/byte map | `0ab637a08e7c436df04db43364ccd92804fc542742e5efe7b7c135fc93b6b241` |
| Bluejay `20_96`, ordered address/byte map | `bbc255f33f61f5838f994ff673bb0fe5cb55c00c56ac2a6d630ab2dff80fd56d` |
| Bluejay `120_24`, ordered address/byte map | `5ee1053236e0a38046849e5cf5a537066aab3d622e7ac4c42bd445cd1cb44b72` |

The exact Arm GNU Toolchain 13.3.Rel1 Linux x86-64 archive was fetched from the official developer.arm.com release path. Its SHA-256 was checked before extraction: `95c011cee430e64dd6087c75c800f04b9c49832cc1000127a92a97f9c8d83af4`. The compiler reports `13.3.1 20240614`. Betaflight is commit `f788303e009a5d3b5f151345db622bd756b0b7e0`, with the three submodules required by `firmware/targets/build.py` at their exact locked commits. Each build used the same fresh KiCad 10.0.8 XML and new output directories.

The official Debian as31 package digest was checked before extraction: `151d1e4ebe762454a1d4d243b4f4f08e5e6488076fbea7dc7836f96b85ac0131`; its executable matched `0b45d13387f5c7f5b99f79c323b999edb65282d1025081d39067154b2d013063`. Bluejay was checked out at `0368d114b72f3939ea49c671b199bf0d13d9079d`, `git fsck --full` passed, and reference HEX digests were checked by the builder. No setting was selected for this board, and no qualified motor-disabled ESC image exists.

## Environment and remaining limits

The host used Python 3.12.16, Node 24.24.0, GCC/G++ 14.2.0 and KiCad CLI 10.0.8. The default A8 run failed because LeakSanitizer cannot operate under this host's ptrace environment. The documented `ASAN_OPTIONS=detect_leaks=0` rerun retained AddressSanitizer and UndefinedBehaviorSanitizer, but did **not** provide leak-detection coverage. Both the failure and the passing rerun are retained.

Local browser replay could not execute. `/usr/bin/chromium` is a wrapper whose `/usr/lib/chromium/chromium` binary is absent; Playwright's configured browser is absent too. The official Playwright install endpoint returned an explicit platform access restriction (HTTP 403). The download was not rerouted. See `b03-browser-replay.log` and `playwright-fetch.log`. The coordinator may separately review the generated local HTML using a supported preinstalled browser; that does not change this lane's failed local-launch evidence.

The ELRS application was not rebuilt in this run. The exact ExpressLRS `a9d4a9cb5b5687c4c9d7e9e7fbdf44ad93651da6`, profiles `c93edbcc6db36fd6d83f0b3f98f9bc3fe4c405b1` and MAVLink `e54a8d2e8cf7985e689ad1c8c8f37dc0800ea87b` sources were recovered, the full pinned Python requirements installed, and the native RF lock comparison passed. PlatformIO installed `espressif8266@4.2.1`, then its selected `usc1.contabostorage.com` mirror returned HTTP 403 for `toolchain-xtensa-linux_x86_64-2.100300.220621.tar.gz`. The installer announced an automatic mirror fallback; it was interrupted on observing the denial (exit 130). No alternative download route or package version was manually attempted. To complete the documented sockets-disabled replay, provide a trusted pre-provisioned cache containing the five packages and four library directories pinned by `rf/build019.py`, with the exact library-content digests in `rf/offline019.lock.json`. This also requires the expected `.piopm` metadata; manually manufacturing it would not establish provenance. The failed provisioning log remains part of the evidence.

There are no physical sensor, bus timing, radio, video, motor, power-sequencing, thermal, structural, thrust, endurance or flight measurements. GPIO and native endpoint agreement does not prove alternate-function/DMA correctness or power-off isolation. The N657 build is a synthetic RAM diagnostic, with persistent boot and live camera DMA still unresolved. The ESC neutral/comparator network remains an electrical blocker. The complete board, exact libraries and BOM, native ERC/DRC and independent fabrication approval remain open. No merge, upload to a device, fabrication export, purchase or physical test occurred in this lane.

## Repeat the primary checks

Use the recovered coordinator's existing composition command, then the exact reproduction instructions in the composed `firmware/targets/README.md`, `simulator/sdk/WORKSHOP.md`, `esc/bluejay018/README.md` and `rf/NURON-RX-19.md`. Keep dependencies and outputs outside the source clone. Use one regenerated native XML for both ARM runs. The compose log and build manifests in this evidence folder record the actual inputs. Do not replace the native build evidence with host-only tests or infer a fabrication pass from an exit-zero reporting command.
