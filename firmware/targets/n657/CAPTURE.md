# Issue 18 · raw BT.656 interlaced capture diagnostic

13 December 2026 · engineering only · based on the N657 RAM diagnostic at 6e32531. Do not install or power a board.

## What the caller supplies

Use one zeroed nv_capture per cold-started tvp_stream after TVP_STREAM_REQUESTED. Keep single ownership of both objects. Supply a qualified standard, a positive maximum slab interval and an overall pair budget in monotonic microseconds to nv_start. Begin DMA only after this point. Pass nv_feed one complete immutable transfer at a time. Provide the first-byte timestamp from the same clock as tvp_start_io.us, a contiguous uint32_t transfer count that wraps, and a latched hardware transfer status. Clear transfer_ok on any FIFO overflow, missed DMA event, partial write, stale ownership, lost source lock or untrusted timestamp. The buffer and result must be disjoint from the capture state and one another. Never let the producer write a slab while the parser owns it.

A transfer contains exactly 1,716 bytes for 525 lines or 1,728 for 625 lines. Alignment may be anywhere in a line, including inside a timing code. The routine accepts uncropped raw eight-bit input in wire order, including horizontal and vertical blanking and timing words. VBI insertion and ancillary streams are outside the tested profile. Reserved video codes outside expected markers fail closed. Pixel contents have no checksum. Copied valid samples with forged sequence and timestamps cannot be detected reliably by this protocol.

Call nv_poll even during silence. The interval also bounds time from nv_start to first timestamp and the age of a slab through the end of processing. Select the limit to include transfer and scheduling latency. The pair budget starts at the slab containing the first EAV of field one. It includes the time to receive and verify the next boundary. On a split marker the earlier slab timestamp is used conservatively. Timing constants in the synthetic test are examples only.

Only NV_READY publishes one pair of field metrics. NV_COLLECT and NV_REJECT zero the output. Never reuse an old output. A data fault stops accumulation and needs explicit resynchronisation with nv_start, a new transfer epoch and cleared producer buffers. Continue the separate decoder health polling after capture failure. Permission loss or a nonmonotonic decoder clock can latch TVP_FAULT and require a qualified cold start. No control path has been added.

## Two-slot diagnostic handoff

The synthetic M55 probe uses a zeroed `nv_queue`. Each slot has 1,728 bytes and begins on a 32-byte boundary. The shorter format leaves 12 bytes unused. The two slots consume 3,456 bytes plus metadata and padding in the debug RAM image. No external-memory placement is assumed.

1. Quiesce the producer before starting or restarting. Use `nv_queue_start` with a qualified width, interval and pair budget. Keep the counter across restarts.
2. `nv_claim` supplies the only writer with a slot, exact capacity and unique ticket. A second claim while writing or a full queue stops capture. Never retain the pointer beyond completion.
3. The platform must stop writes, check hardware status and make the data visible before `nv_finish`. Supply the original lease, actual byte count, transfer serial and first-byte timestamp. A stale ticket, modified address, discontinuity or partial transfer discards the queue. A stopped queue cannot revoke a hardware writer.
4. `nv_take` consumes the oldest completed slot and polls during silence. It can consume the previous slot while a writer holds the other. Only NV_READY publishes results. Finish draining within the declared interval, including queueing and parsing.

All calls are serialized. The tests demonstrate ownership bookkeeping and rejection, with synthetic transfers. They do not establish DMA reachability, cache line size or maintenance, interrupt scheduling, physical transfer length, source lock or sustained bandwidth. An integration still needs a hardware abort and quiescence handshake, memory barriers and a bounded service schedule. Do not drive a camera or configure peripheral registers with this probe.

## Timing and wiring

[ITU-R BT.656-5, December 2007, table 1 and §2.4, pp. 3–5](https://www.itu.int/dms_pubrec/itu-r/rec/bt/R-REC-BT.656-5-200712-I%21%21PDF-E.pdf) defines the digital line numbering and timing reference codes. The parser checks the current EAV against the following SAV. The next EAV may legitimately change field or blanking. It finds the second-to-first field transition within one cycle, verifies every subsequent row, and requires another such transition before returning metrics. The 54-row crops cover lines 115–168 and 377–430 in a 525-line cycle and lines 140–193 and 453–506 in a 625-line cycle. Each active row uses the existing [vision crop](VISION.md). No inter-field blending or inference occurs.

[TI TVP5150AM1 SLES209E, October 2011, pp. 15–18, 44 and 53](https://www.ti.com/lit/ds/symlink/tvp5150am1.pdf) supplies line lengths, code positions and decoder standard selection. Require the BT.656-4/5 timing profile and verified source lock. Nonstandard video and older timing revisions need separate qualification. TVP_STREAM_REQUESTED alone does not prove these conditions.

[ST DS14791 Rev 11, §§3.27 and 4, table 21, pp. 51–52, 125–127 and 133](https://www.st.com/resource/en/datasheet/stm32n657z0.pdf) supports a possible raw synchronous input on the existing pads. The native export and CSV are checked by capture_tests/oracle.py. Studio and board assignments remain unchanged. No GPIO or peripheral registers are touched.

| Signal | VFBGA142 pad | Port | Candidate raw input |
|---|---|---|---|
| D0, D1 | P11, R11 | PA9, PA10 | AF9 |
| D2, D3 | A8, B8 | PC8, PC9 | AF9 |
| D4, D5 | C14, G14 | PB0, PN9 | AF9, AF10 |
| D6, D7 | D15, E12 | PB6, PB7 | AF9 |
| Clock | P13 | PA6 | AF9 |

PSSI is a candidate only. It shares circuitry and interrupt resources with DCMI. Do not infer raw marker retention from a DCMIPP image buffer. Do not enable the optional PSSI ready or data-enable pins, drive the decoder or enable a clock output. Keep PA6/BOOT1 and PB7/I2CSEL strap behaviour and the independent hardware gate intact. Confirm raw byte order, sample edge, reset high impedance, DMA and cache ownership, service latency, sustained bandwidth, watchdog and recovery against the reference manual and on authorised hardware. No evidence yet supports real-time operation, power savings or hardware isolation.

## Reproduce

Run the [two full cross-builds and comparison](../README.md) with fresh native XML. The host test command below includes the parser, the stream startup fixtures, an independent Python pixel calculation, and the nine pin checks.

```sh
kicad-cli sch export netlist --format kicadxml -o /tmp/nuron-n6.xml hardware/rev-b0/the1darkj-whoop-aio.kicad_sch
sh firmware/targets/test.sh /tmp/nuron-n6.xml
```

Historical comparison before the queue change. Two local Arm GNU 13.3.Rel1 builds gave identical n657-ram ELF SHA-256 52ff966a58aca32405184208510eb9ae16badbffccab40db968943ea6ecc3d18. Linked text rose from 5,136 to 7,384 bytes and BSS from 12,384 to 22,432 bytes, including synthetic test buffers. No mass change. No hardware execution. The host probe passed 24 complete pairs across 12 initial alignments and rejected 36 injected faults. The second host test used varying pixel and row content at 16 starting offsets across both standards and rejected ten invalid streams. Both Arm builds include the positive probe and parser. Fault injection and the file replay harness run on the host only.
