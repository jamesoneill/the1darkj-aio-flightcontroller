# the1DarkJ Nuron AIO Whoop • diagnostic firmware

**Rev B0 • [Issue 18](https://github.com/jamesoneill/the1darkj-aio-flightcontroller/issues/18) • Offline engineering only**

Keep all images off hardware. The configuration is provisional. No target has been authorised for installation. This build follows the issue 15 schematic split. It supplies no measured mass, power or endurance results.

## What runs

- The Betaflight AT32F435CGU7 build includes a lowest-priority 100 Hz diagnostic task. It clears its estimate on every tick, invalidates history while armed and makes no sensor transactions while armed. Its estimate goes only to a local diagnostic record. No pilot, motor, mixer, navigation or AI consumer reads it. The [motor-null adapter](down/README.md) acquires uncalibrated raw diagnostics on the AT32 sensor buses. Both images leave the estimator inactive.
- The post-startup PMW3901 and VL53L1X code uses explicit bus and clock callbacks. A sample requires a prior optical burst, valid range, bounded age and skew, a calibrated matching gyro window and acceptable optical quality. The host tests use synthetic inputs. The proposed polling rate still needs a timing budget. A successful tick does not demonstrate a usable driver on hardware.
- The STM32N657 Cortex-M55 diagnostic links a synthetic BT.656 active-line test and CRC in the upstream RAM debug layout. The [decoder probe](../../docs/NURON-DECODER-15.md) adds simulated cold startup, two output-enable checks, timing markers, luma, field boundaries, expiry, rollover and revocation during processing. Separate RX and RW program headers describe the linked sections. Hardware protection, live camera capture, external memory boot and inference are unverified.
- The [issue 15 flight allocation](../pilot015/betaflight-resources.h) reserves PB8 on U101.45. The target drops the reservation macro after checking it, and its linked pin lookup excludes PB8. Never drive this pin. Direct register writes could bypass the lookup. Independent video and radio operation through fault states still require physical tests.

## B0.3 diagnostic changes

The [AT32 startup and resource review](AT32-REVIEW.md) applies to both variants. The [two-slot N657 queue](n657/CAPTURE.md) is exercised by the synthetic RAM probe. No active sensor feeds the flight controller's navigation or pilot inputs. The [host receive helper](../ai_link.h) is a separate replay model. A companion restart from sequence 42 to zero is rejected. A restart indistinguishable from a valid wrap, a forged fresh timestamp, and missed polling across a complete 32-bit clock period need independent session and timing guarantees. A valid packet alone cannot establish those guarantees.

## Pilot video contract

Keep the original Rev A5 files as historical inputs. This target uses the [Rev B0 assignment table](../pilot015/pin-resource-allocation.csv). The build records the digests of this table, the resource header, the checker and the native XML. The two allocation files replace the archived PB8 output assignment with a reservation, with updated header notes and links to the [source register](../../rev-a5-source/flight/source-register.md). The separate 10 kΩ R622 substitution is excluded.

| Net | Only allowed endpoints |
|---|---|
| FC_VIDEO_DISABLE | U101.45, R105.1, R623.1 |
| VIDEO_EN | Q620.3, R622.2, U620.2 |
| VIDEO_GATE | Q620.1, R623.2, R624.1 |

R622 remains the 100 kΩ VBAT pull-up in the schematic. Leave Q620, R623 and R624 unpopulated. The checks also cover the R105, Q620 and R624 ground returns. A netlist cannot establish that the enable voltage is adequate, that the actual boards omit those parts or that pilot video survives a fault.

## Host tests

From the project root on Linux or WSL2, use Python 3.10 or later and GCC with UBSan. Run the first command alone for the synthetic suite. Add the native KiCad export to check the published schematic.

```sh
set -eu
sh firmware/targets/test.sh
work=$(mktemp -d)
kicad-cli sch export netlist --format kicadxml -o "$work/net.xml" hardware/rev-b0/the1darkj-whoop-aio.kicad_sch
sh firmware/targets/test.sh "$work/net.xml"
```

The checks cover SPI failures, ULD return codes, wraparound, rejected timestamps, lost calibration, arm inhibition and re-priming. The existing FC checker compares 49 U101 pins, 33 resource definitions and four timer rows. The wiring check covers 50 complete signal groups and 66 individual rail connections. It compares all 142 N657 balls with the project pin map, checks the clock supply-bank assignments separately and records the CSV digest. AI_NRST is still a single unsupervised endpoint. It rejects 202 disconnections, 236 decoder and memory faults and 14 pilot fault cases, including the old direct PB8 connection, duplicate or malformed endpoints, populated disable components and the historical pull-up substitution. Those XML checks cannot establish alternate-function correctness, electrical isolation or netlist provenance. Always regenerate XML from the exact checkout.

## Prototype boot-memory boundary

The native export must match all six U1301 port-2 signals through to U321, the three 10 kΩ pull-ups, both local bypass capacitors and the 3V3_AI_AUX and ground connections. The [project sheet](../../hardware/rev-b0/sheets/06-vision-memory.kicad_sch) identifies U321 as W25Q256JVEIQ PROTOTYPE ONLY, with an empty footprint field. Compare the [Winbond pin assignment](https://www.winbond.com/resource-files/W25Q256JV%20SPI%20RevR%2005042026%20Plus.pdf) against the exact selected package before placement. The [ball map](../../integrated/revb0/13-ai-n657-pinmap.csv) is a connectivity reference. The provisional part, footprint, ROM boot mode, flash power-on state and VDDIO3 electrical mode remain unqualified. Resolve AI_NRST at U1301.C2 and the shared BOOT1/pixel clock at P13 before claiming persistent boot. The RAM probe has no external flash transactions.

## Cross-build and compare

Continue in the same shell with Git, GNU Make, KiCad 10.0.8 and [Arm GNU Toolchain 13.3.Rel1](https://developer.arm.com/downloads/-/arm-gnu-toolchain-downloads) on PATH. The Linux x86-64 Arm archive used for review has SHA-256 `95c011cee430e64dd6087c75c800f04b9c49832cc1000127a92a97f9c8d83af4`. The external checkout requires GitHub access. The build copies pinned sources to disposable directories. Keep output directories outside both repositories.

```sh
git clone --branch 2026.12.1 --depth 1 https://github.com/betaflight/betaflight.git "$work/bf"
git -C "$work/bf" submodule update --init --depth 1 -- src/config lib/modules/mavlink lib/modules/dronecan/libcanard
for run in b1 b2
do
    python3 -B firmware/targets/build.py --bf "$work/bf" --netlist "$work/net.xml" --out "$work/$run" --jobs 4
done
python3 -B firmware/targets/verify.py "$work/b1" "$work/b2" >"$work/elf-audit.json"
cat "$work/elf-audit.json"
```

Each run creates logs, maps, symbol tables, ELFs and a SHA-256 manifest. The verifier checks both runs, segment permissions, diagnostic task linkage and the FC GPIO masks. It deliberately corrupts the PB8 mask in both FC ELFs and the LOAD permissions in all three images in memory. File paths in maps may vary.

| ELF | Interpretation |
|---|---|
| fc-null | Null motor device, ESC serial and four-way paths excluded. No physical safety claim. |
| fc-resources | Link comparison only. Motor symbols are present. Never flash this image. |
| n657-ram | Synthetic self-test in the N657 RAM link layout. Persistent boot remains unresolved. |

The CUST and WHOOPB0DEV identifiers are local build values. The code does not register an upstream board. The raw diagnostic adapter still needs independent review, measured bus timing, startup validation, sensor synchronisation and gyro calibration. Electrical qualification, DMA, gyro orientation, voltage scaling, DShot, radio, sensor recovery, power sequencing and independent review remain open.

## Source and licensing

The standalone diagnostics and test tools use the project MIT licence. The two Betaflight diffs modify upstream source and follow [GPL-3.0-or-later](GPL-3.0.txt). The build restores unified-diff context spaces in bf-nuron.diff. Preserve all upstream notices. No vendor SDK, startup assembly, sensor firmware or linked binaries are committed. CI retains only two diagnostic ELF files alongside build manifests and licence references. Keep the matching source checkout, pinned upstream and submodules, local patches and scripts with any review copy. Do not redistribute or install those artifacts.

- [Betaflight 2026.12.1 source](https://github.com/betaflight/betaflight/tree/f788303e009a5d3b5f151345db622bd756b0b7e0) supplies the scheduler, AT32 platform and STM32N657 RAM linker and startup files. The builder checks all three required submodule commits against that tree.
- [PixArt PMW3901MB v1.00, pp. 9–11](https://atta.szlcsc.com/upload/public/pdf/source/20250520/4D9499F68A71D8AC420C60A53D5599FD.pdf) gives transaction timing. Verify the exact burst format and startup sequence for the selected module before binding the adapter.
- [ST UM2510 Rev 7, pp. 6–7 and sections 7.7–7.24](https://www.st.com/resource/en/user_manual/um2510-a-guide-to-using-the-vl53l1x-ultra-lite-driver-stmicroelectronics.pdf) describes the VL53L1X ULD operations.
- [TI TVP5150AM1 SLES209E, section 3.14](https://www.ti.com/lit/ds/symlink/tvp5150am1.pdf) and [ITU-R BT.656-5, pp. 4–5](https://www.itu.int/dms_pubrec/itu-r/rec/bt/R-REC-BT.656-5-200712-I%21%21PDF-E.pdf) support the synthetic video test.
