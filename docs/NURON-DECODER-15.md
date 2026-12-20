# the1DarkJ Nuron AIO Whoop · Rev B0 decoder evaluation

13 December 2026 · [Power issue 15](https://github.com/jamesoneill/the1darkj-aio-flightcontroller/issues/15) · private evaluation only. Keep the board unpowered.

## Coordination

Power owns the six BGA connections and camera reset bias. The flight diagnostic adds a synthetic N657 test to exercise those same controls with a line of video. Layout regenerates only the partial board. Validation preserves the existing CSI, pilot separation and ESC migration checks. Base is the reviewed five-PR file combination followed by the private PB8 change. This work is for a separate review after those dependencies. No connection to a device is permitted.

## Circuit

The unmodified B0 had only bias resistors at the decoder controls. Historical commits 7a114c8, 0788ee1 and 2d66be14 were reviewed against integration 89fda76. Preserve the newer pilot-video split and regenerate the board. Do not restore the legacy A5 allocation. It would reuse B9 and B14 assigned to USART3. The draft keeps 533 on-board symbols and the same fitted inventory. No measured mass, energy or endurance change is available.

| Signal | U1301 | Far end | Released bias |
|---|---|---|---|
| DEC_SCL | N15 PB10 I2C2 AF4 | U303.21 | R312 2.2 kΩ AUX |
| DEC_SDA | N14 PB11 I2C2 AF4 | U303.22 | R313 2.2 kΩ AUX |
| DEC_RESET_N | N13 PB12 | U303.8 | R310 10 kΩ moved from ground to AUX |
| DEC_PDN | A14 PE0 | U303.28 | R311 10 kΩ AUX |
| AI_TAP_DISABLE | L4 PF3 | U302.6 | R307 100 kΩ AUX |
| CAM_CLK_DISABLE | K3 PF5 | U304.1 | R308 10 kΩ MAIN |

[ST DS14791 Rev 11](https://www.st.com/resource/en/datasheet/stm32n657x0.pdf), Fig. 7 and Tables 18, 20, 25 and 67, underpin the 142-ball cross-check. Open-drain only, no internal pulls, ADC switches open. Keep PDN released. No switch bypass. The diagnostic has no board I/O. A hardware permit must interlock the pins and bus even if software stalls.

## Driver and RAM probe

[TVP5150AM1 SLES209E](https://www.ti.com/lit/ds/symlink/tvp5150am1.pdf) pp. 24–26, Table 3-11, p. 33 Table 3-13 and [SLEA108](https://www.ti.com/lit/an/slea108/slea108.pdf) §2 inform the sequence. Cold rails and a quiet bus are mandatory. Settle for at least 20 ms, pulse RESETB low for 2 ms with PDN high, then leave 200 µs quiet. The model checks ID 0x5150 at 7-bit address 0x5c, sinks the tap control, writes 03h = 09h, checks readback and reads C2h bit 2 before requesting the clock. It never writes the interrupt controls. A stream request does not establish sync, frame validity or a usable camera.

The driver tracks the last monotonic sample separately from the transition time. A latched permit loss, timer rollback, NACK or bad readback results in a fault. An orderly stop on healthy rails releases the gates, requests 03h = 01h after configuration and checks the result. Emergency revocation releases without bus traffic. Do not use readback as power-off authorisation. Restart requires a fresh zeroed instance and qualified cold rails.

The RAM diagnostic runs this driver with synthetic callbacks and an immutable row. A line must start after confirmed clock release. Reject future, stale, repeated or malformed lines and re-check permission and elapsed time after processing. Keep full-width timestamps for ordering. The exported 32-bit line time is a low word only. The five-microsecond fixture budget is artificial. Actual DMA, cache ownership, interrupt latency, clock domain alignment, periodic polling, boot memory, image lock and full frame capture are unresolved. No firmware image is authorised for installation.

## Open electrical findings

- U301.8 feeds the pilot and U301.7 feeds the AI switch. Both share a package and the FC-derived rail. Termination, live-source leakage and fault isolation need qualification. [TMUX1072 SCDS382C](https://www.ti.com/lit/ds/symlink/tmux1072.pdf) §§6.5 and 8.4.1 specify an internal pull-down and a 1.45 V high threshold. R307 at 2.3 V yields 8.5 µA at that threshold. The combined leakage allowance remains unproven. Do not permanently enable the tap.
- All six MCU pads use MAIN while five pull-ups use AUX. Open drain cannot block clamp currents. Prove rail sequencing, inactive pins and hardware isolation through reset, loss of either supply, watchdog and brownout. Confirm boot straps on PA6 and external memory reset before any live work.
- [SN74LVC1G125 SCES223U](https://www.ti.com/lit/ds/symlink/sn74lvc1g125.pdf) §§5.3, 5.5 and 7.3.3 require controlled edge rate and defined inputs. With a provisional 9 pF load, R308 release through 10 kΩ models about 49 ns/V over 0.8–2.0 V at 3.3 V versus 10 ns/V specified. U304.2 also lacks a defined state with MAIN active and AUX off. R309 biases the output side only. TVP §3.21.4 suggests evaluating a separate 10 kΩ pulldown. Verify timing, loading, leakage and boot before adopting any component change.
- The 037 hold-up model at 80% capacitance, 3.0 to 2.8 V and 0.5 W gives 855.11 µs. Ten 27-clock transfers plus bus gaps and the final wait already need 936.7 µs at 400 kHz before stretching. A stalled bus is unbounded. Keep emergency isolation independent of I²C and software. Leave standby disabled.

## Review commands

Use the cross-build instructions in [the diagnostic guide](../firmware/targets/README.md). Reproduce from a fresh review tree with full Git history.

```sh
python3 -B integrated/generate_n657_breakout.py
python3 -B hardware/assemble_rev_b0.py
python3 -B hardware/place_rev_b0_study.py
python3 -B validation/test_decoder015.py -v
python3 -B integrated/revb0/retention037/decoder_budget015.py
out=$(mktemp -d)
kicad-cli sch export netlist --format kicadxml -o "$out/net.xml" hardware/rev-b0/the1darkj-whoop-aio.kicad_sch
sh firmware/targets/test.sh "$out/net.xml"
python3 -B -m unittest discover -s validation -v
```

The private decoder export changes seven of 1,695 endpoints from the pilot version. The partial board gains six net assignments and four opens. KiCad still reports 16 ERC errors, 57 clearance errors and 405 opens. U302, U304 and all six bias resistors remain absent from the partial placement. No manufacturing approval.
