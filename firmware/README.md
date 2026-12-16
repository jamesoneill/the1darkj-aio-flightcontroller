# Companion advisory protocol — host test only

`ai_link.h` and `ai_link.c` implement a small CRC16-protected framed UART *advisory* protocol between a future AI companion and flight-controller firmware. This is **not a Betaflight target, pull request, or running flight firmware**. Using these files does not permit an AI companion to control the motors.

Layout: `0xA6 0xC3`, 1 byte protocol version, 1 byte type, 2 byte sequence LE, 4 byte timestamp LE, 1 byte payload length (0–40), payload, 2 byte CRC16-CCITT-FALSE. Maximum buffer 53 bytes. Companion velocity advisory (type 2) payload is 7 bytes: desired vx/vy in mm/s, desired yaw in mrad/s, confidence percent. Outputs are bounded to ±500 mm/s and ±500 mrad/s in *this helper only*.

A frame is **rejected** if it fails version/CRC/buffer checks, if older than 100 ms at evaluation (with proper modulo micros rollover arithmetic), if sequence numbers are duplicate/behind, or if the airframe safety state fails. Safety contract requires pilot assist explicitly active, a valid RC link, pilot arm flag, valid downward range and flow, adequate battery and no FC failsafe. Use `ai_link_receive_advisory()` as the stateful receive boundary: it combines wire decoding, CRC/type/age/safety checks and sequence tracking. Call `ai_link_current_advisory()` on every control-loop iteration, including iterations with no UART packet. It rechecks age and all safety flags and clears/revokes advice on rejection. Once revoked, cached advice cannot become active again; a fresh valid sequence is required. Replay history survives timeout, corrupt packets and safety loss. `ai_link_receiver_reset()` is for initialization or an explicit pilot-authorized session reset. The lower-level decode, accept and sequence functions remain available, but using them separately does not provide the combined policy.

The firmware that ultimately calls these helpers must gate the command physically, maintain a hard maximum roll/pitch/thrust authorization limit, apply independent authority/failsafe policy, choose a safe handover mode, validate transport direction, handle 50/100 ms stale receive bursts and calibrate coordinate systems. Automatic hover is not guaranteed by optical flow alone.

Host test: `gcc -std=c11 -O2 -Wall -Wextra -Werror -pedantic ai_link.c test_ai_link.c -o test_ai_link && ./test_ai_link`. Hardware testing remains pending. See [offline Betaflight and N657 diagnostics](targets/README.md) for the separate cross-builds and the PB8 reservation. No image is approved for installation.

STM32N6 companion still needs its bootloader, 32 MiB flash memory code/memory layout, core and analog rail sequencing, CVBS BT.656 field handling, actual low-power models, NPU compiler and UART electrical isolation.

All advisory outputs are cleared when acceptance fails. Timestamps must already use the FC's microsecond clock domain; clock synchronization/conversion is not implemented. Nominal 32-bit clock wrap is handled, but the caller must poll regularly and revoke a session after a clock reset or a gap of an entire wrap period. These helpers do not implement roll, pitch, thrust, UART scheduling or a Betaflight control path.

`check_fc_resources.py --netlist <fresh-native-netlist.xml>` compares the provisional resource fragment with all 49 AT32F435CGU7 package pins in a native Rev B0 netlist, 33 GPIO resource definitions, four motor timer entries and DMA allocation uniqueness. It refuses conditional fragments because it is not a C preprocessor. A successful result establishes consistency only; it cannot establish a working target or hardware readiness.

Current results, source links and the remaining implementation milestones are in [issue 5 flight plan](ISSUE-5-FLIGHT-PLAN.md).
