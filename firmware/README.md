# Companion advisory protocol — host test only

`ai_link.h` and `ai_link.c` implement a small CRC16-protected framed UART *advisory* protocol between a future AI companion and flight-controller firmware. This is **not a Betaflight target, pull request, or running flight firmware**. Using these files does not permit an AI companion to control the motors.

Layout: `0xA6 0xC3`, 1 byte protocol version, 1 byte type, 2 byte sequence LE, 4 byte timestamp LE, 1 byte payload length (0–40), payload, 2 byte CRC16-CCITT-FALSE. Maximum buffer 53 bytes. Companion velocity advisory (type 2) payload is 7 bytes: desired vx/vy in mm/s, desired yaw in mrad/s, confidence percent. Outputs are bounded to ±500 mm/s and ±500 mrad/s in *this helper only*.

A frame is **rejected** if it fails version/CRC/buffer checks, if older than 100 ms at evaluation (with proper modulo micros rollover arithmetic), if sequence numbers are duplicate/behind, or if the airframe safety state fails. Safety contract requires pilot assist explicitly active, a valid RC link, pilot arm flag, valid downward range and flow, adequate battery and no FC failsafe. Sequence tracker is a separate call and **must** be invoked by an integrated receiver to enforce replay control; this helper does not automatically call it.

The firmware that ultimately calls these helpers must gate the command physically, maintain a hard maximum roll/pitch/thrust authorization limit, apply independent authority/failsafe policy, choose a safe handover mode, validate transport direction, handle 50/100 ms stale receive bursts and calibrate coordinate systems. Automatic hover is not guaranteed by optical flow alone.

Host test: `gcc -std=c11 -O2 -Wall -Wextra -Werror -pedantic ai_link.c test_ai_link.c -o test_ai_link && ./test_ai_link`. Hardware testing **not performed**; no firmware uploaded to AT32/STM32/ESC, no real Betaflight target or NPU binaries compiled.

STM32N6 companion still needs its bootloader, 32 MiB flash memory code/memory layout, core and analog rail sequencing, CVBS BT.656 field handling, actual low-power models, NPU compiler and UART electrical isolation.
