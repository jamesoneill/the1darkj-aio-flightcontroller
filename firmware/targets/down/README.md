# Rev B0.3 work on downward sensing

13 December 2026 · [Issue 18](https://github.com/jamesoneill/the1darkj-aio-flightcontroller/issues/18) · Private engineering draft on parent 04f5436. Keep all images off hardware.

## Diagnostic path

The 100 Hz, lowest-priority Betaflight task on the motor-null build calls `nuronSampleTick` with the AT32 adapter. A probe can inspect raw counts and quality, range in mm and a sample flag for this tick in `nuronSamples`. The resource comparison build omits this path. Both builds leave the calibrated estimator unbound. The independent `nuronDownLog` therefore stays off or armed. No control consumer reads these observations.

- `at32.h` checks configured SPI2 and I2C2 pins before claiming sensor pins. PA8 selects U503, PB9 resets it and PC14 controls U504 via open drain. The PB8 reservation remains. The board config fixes Betaflight’s 800 kHz default to the sensor’s 400 kHz limit and rejects internal pull-ups. J501 has no fitted head. Only U504 at 0x29 is supported. The AT32 HAL uses 0x52 on the wire and a 16-bit index. Calling Betaflight’s eight-bit register helper would alias 0x010F.
- SPI2 checks for a free bus before inserting a zero-length queue terminator under Betaflight’s priority guard. The transfer temporarily disables SPI DMA requests, selects mode 3 and checks APB1 against the divide-by-128 clock ceiling. It restores both control registers before handing any queued request back to Betaflight. The polling loops have finite iteration counts. The AT32 I2C timeout is a per-flag iteration guard. Neither mechanism proves the scheduler deadline.
- `board.c` splits initialisation across scheduler ticks. It checks both PMW IDs, performs a software reset and the five clearing reads, applies 73 writes with a 100 ms pause, then checks identity again. The two 50 ms reset waits and the substitution of the physical reset line for the library's initial CS-only pulse require bench confirmation. The write hold is 36 µs, followed by a 46 µs gap. Optical samples require a baseline and a motion report. Lost transfers invalidate that baseline.
- The range path verifies boot and model, applies 91 configuration bytes with 2.8 V I/O overrides at 0x2E and 0x2F, performs the initial range, clears, stops, applies the two VHV settings and restarts. The active-high status is polled. A report requires raw status 9, a non-sentinel distance and a successful interrupt clear. The same 15-byte result block contains the stream counter at 0x008B. The diagnostic withholds count zero because the first completed range lacks the sensor’s wraparound check. It also withholds a count already cleared, including when the previous observation failed status or freshness checks. A new count can produce a report across the sensor’s 0xFF to 0x80 rollover. [ST result handling](https://github.com/pololu/vl53l1x-st-api-arduino/blob/efe4fafae8aed7b880b21ddec5fdfd51ae62ae6e/vl53l1x-st-api/vl53l1_api_core.c#L2457-L2466) · [ST stream counter](https://github.com/pololu/vl53l1x-st-api-arduino/blob/efe4fafae8aed7b880b21ddec5fdfd51ae62ae6e/vl53l1x-st-api/vl53l1_core.c#L177-L182). A 250 ms state timeout and 50 ms observation-age gate are software policies. The range timestamp records polling of data-ready, never photon exposure time. The motor-null path now reads [status at 0x0089 through distance at 0x0096–97](https://github.com/stm32duino/VL53L1X/blob/5aa46e743913186c448aaf86dd0f12071fddc0a2/src/vl53l1x_class.h) in one 15-byte transaction. This removes a scheduler interval between status and distance. Sensor-side latching and sample freshness across updates remain unverified. At 400 kHz, the transfer requires at least 427.5 µs for two addresses, two index bytes and 15 data bytes with acknowledgement clocks. This excludes bus conditions, stretching, software and interrupts. Measurements can be rejected or missed.
- The arm flag at entry permanently revokes the raw session until cold restart. Arming never initiates new transactions or attempts a shutdown transaction. Startup and range bus faults latch the session off. Optical contention during capture drops that observation and forces a fresh baseline. There is no claim of physical sensor shutdown, power containment, automatic bus recovery or safe operation while armed.

## Reproduce

Use the [host and Arm commands](../README.md). The test script includes synthetic transport faults. To compare the retained configuration table bytes directly with both upstream commits, additionally run from the repository root with GitHub access.

```sh
work=$(mktemp -d)
git clone https://github.com/bitcraze/Bitcraze_PMW3901.git "$work/pmw"
git clone https://github.com/stm32duino/VL53L1X.git "$work/vl"
python3 -B firmware/targets/tests/check_tables.py "$work/pmw" "$work/vl"
python3 -B -m unittest discover -s validation -p test_fc_resources.py -v
```

Historical comparison before the contiguous read change. Two independent build directories from the same checkout produced these matching SHA-256 digests using Arm GNU 13.3.Rel1. The host tests exercised 296 single-operation transport failures through the first complete paired cycle, ten additional rejection cases, a nominal startup across a 32-bit timer wrap, and all 16 prior FC resource tests. They use a synthetic transport under UBSan. The ELF audit verifies the raw task call and adapter symbols only on the null-motor build, plus the original PB8 and load permission checks.

| Diagnostic | SHA-256 | Text / data / BSS bytes |
|---|---|---|
| fc-null | `b19cffca837c3ff75091353be50e7faa9131228338d1b359590e2d761aa31d82` | 484798 / 6008 / 67700 |
| fc-resources | `40a5589f885451ebe883d90644dda347a49fd6b99fafaf2e9a51e5ee3fb502de` | 505271 / 6160 / 75128 |

Null-motor text increased 4400 bytes, data 8 bytes and BSS 188 bytes relative to 04f5436. No hardware changes. Current, CPU load, temperature and endurance remain unmeasured. Independent review still needs to check reset behaviour, SPI arbitration with the OSD, fault recovery, ToF sample coherence and timing, pull-ups during reset, orientation, optical limits and a time-aligned calibrated gyro window before any use of estimates. The flight and fabrication gates remain closed.

## Sources and licences

- [ST DS12385 Rev 8, pp. 1, 16, 18](https://www.st.com/resource/en/datasheet/vl53l1x.pdf) covers bus ceiling, identification and I/O levels. [ST UM2510 Rev 7](https://www.st.com/resource/en/user_manual/um2510-a-guide-to-using-the-vl53l1x-ultra-lite-driver-stmicroelectronics.pdf) covers ULD sequencing. [ST default bytes and API](https://github.com/stm32duino/VL53L1X/blob/5aa46e743913186c448aaf86dd0f12071fddc0a2/src/vl53l1x_class.cpp) are from the STM32duino port. The notice appears with the table.
- [PixArt PMW3901MB v1.00 pp. 1, 10–11](https://atta.szlcsc.com/upload/public/pdf/source/20250520/4D9499F68A71D8AC420C60A53D5599FD.pdf) gives the 2 MHz limit and timing. [Bitcraze MIT register data](https://github.com/bitcraze/Bitcraze_PMW3901/blob/374d488ebbf23b51797ea18141eec8e9c4d9bdd7/src/Bitcraze_PMW3901.cpp) is reproduced with its licence in sensor_tables.h. The reference library's higher clock was deliberately excluded. The [upstream burst layout](https://github.com/bitcraze/crazyflie-firmware/blob/master/src/drivers/interface/pmw3901.h) corroborates the existing offsets. The exact selected sensor lot and startup sequence still need qualification.
- [Betaflight 2026.12.1](https://github.com/betaflight/betaflight/tree/f788303e009a5d3b5f151345db622bd756b0b7e0) supplies the AT32 peripheral library, SPI segment queue and scheduler. The Betaflight adapter and patch follow GPL-3.0-or-later. No linked images are distributed.
