# Rev A7 first-article and four-unit acceptance plan (NOT EXECUTED)

**Gate 0 / before ordering:** complete ELRS RF, N6 CPU and SMPS sections, all schematics and all missing footprints, KiCad ERC/DRC, verified production netlist and complete BOM/CPL; design review sign-off. If any check is missing, do NOT send files to fab.

**Gate 1 / bare PCB:** manufacturer layer stack, impedance and impedance coupons, fiducials, castellations/pads and solder mask, X-ray for BGA/QFN, continuity and assembly drawings; dry-fit camera, power capacitor, GPS coax and underside optical lens into custom frame; check battery/prop guards.

**Gate 2 / power without motor drivers fitted or enabled:** current-limited laboratory 1S supply, short-circuit check, cell reverse/polarity review, battery insertion spikes, regulator startup/step loads at 4.2V / 3.7V / 3.0V / selected minimum voltage, OCP and brownout, thermal and EMI. Verify +3V3 always-on domain survives AI off/on and sudden camera VTX load.

**Gate 3 / programming and comms:** SWD/C2 flash recovery and bootloader, MCU clock/USB power domains, UART ELRS receiver failsafe, UART GNSS outdoor antenna acquisition, gyro SPI interrupt, optical-flow valid/invalid and down range valid/invalid, model-flash read/write, data-bus timing and correct PAL/NTSC capture without degrading pilot picture.

**Gate 4 / motor stage WITHOUT PROPELLERS:** check ESC reset-state gates, switching overlap/deadtime, high-/low-side MOSFET temperatures, current sense calibration, motor ordering matching printed arrow, DShot and optional bidirectional telemetry, electrical noise injected into compass/GPS/video/sensors, low-battery step-load performance. Reject if current spikes or uncontrolled commutation.

**Gate 5 / restrained flight:** prop and motor clearance, failed-sensor recovery, manual pilot override, loss-of-AI and ELRS signal reaction, watchdog and safe disarm, deliberate thermal load, vibration logs, low-volt cutoff and controlled descent. Outdoors only where permitted and with site precautions.

**Gate 6 / repeatability:** run all approved test points for P1-001, P1-002, P1-003, P1-004, capturing serial, firmware SHA, schematic & PCB revision, power supply, weather/lighting, hover watts, case temperature, RF link quality and PASS/FAIL evidence. Keep all four grounded until first-article passes.

No tests in this plan have been performed. The original four-unit test records in `manufacturing/unit-validation-records.csv` still have NOT_RUN status.
