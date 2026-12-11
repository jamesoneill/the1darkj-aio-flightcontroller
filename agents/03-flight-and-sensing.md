# Flight & sensing agent — first PR: Betaflight target integration

Scope: `firmware/`, `integrated/03-flight-imu.kicad_sch`, `integrated/04-flow-tof.kicad_sch`.

## Work
1. Create a native Betaflight board target/config for the *actual* AT32F435 pin map, gyro SPI/interrupt, 4 DShot timer/DMA channels, UART ELRS, GPS, VTX control, ADC, USB/SWD, and downward sensor interfaces.
2. Implement/port compatible optical-flow + downward ToF acquisition, with timestamps, quality, gyro rotation compensation, height validity and out-of-range behavior. Verify current Betaflight feature/config support; no guessed compile flags.
3. Preserve manual control and failsafe regardless of AI status; AI commands must have bounded authority, expiry and a tested reject path.
4. Build Betaflight and motor-free test image for exact target, record commit hash, toolchain and output. No propellers during bench bring-up.
5. Bench data and real control performance remain NOT TESTED until first article hardware exists.

## Acceptance
- Build logs and tests, compiled firmware hashes where possible; independent reviewer verifies correctness.
- No autonomous-hover claims based purely on optical flow math.
- Downward sensor optical aperture and clearance validated against mechanical PCB.
