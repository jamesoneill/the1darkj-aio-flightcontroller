# WHOOP AIO A4/P1 — connected lean sensor subsection

**Engineering schematic for integration. Not a complete AIO or a fabrication release.**

The circuit takes the main flight-controller 3.3 V supply and directly interfaces one PMW3901 flow sensor and one downward VL53L1X to the flight MCU. The optional front-head pad bank is included but no remote head is fitted in the four-unit baseline. There is no sensor hub and no second scene camera.

## Concrete circuit

U501 is a candidate TPS7A0220PDBVR, providing 2.0 V for the flow core; U502 is a candidate TPS7A0228PDBVR, supplying the 2.8 V ranging domain. Both follow the flight supply and are independent of AI enable. Their input and output capacitors are connected. These are real orderable part numbers checked against TI; stock and the approved purchasing BOM still need checking at release [2].

The PMW3901 support network and pin assignments follow PixArt Rev 1.40. Its VREG pin supplies only its local bypass capacitors. The custom footprint uses the manufacturer's numeric land geometry and includes the grounded centre pad. The lens selection is L214-ZSZ. Pin20 LED_N is left open in this draft; the public document refers to an unavailable Appendix A, so the correct unused-pin treatment is an explicit supplier-confirmation gate. The paste pattern is an engineering proposal requiring assembly approval [1].

The downward ToF has its local decouplers. Its DNC pad has no signal net; its unused interrupt is open. The FC polls measurements. Two shared I2C pull-ups go to 2.8 V. Each sensor has a separate XSHUT pull-up and MCU control. The initial 3.6k bus pull-ups must be checked against actual rise time and harness loading [3].

IF1 is a **logical interface symbol**, excluded from board placement and purchasing. It represents the upstream controller and power source for standalone ERC. It is not an extra MCU or connector. The single power flag on PMW_CORE describes the supply after the actual R501 filter; it does not invent an upstream regulator.

## Interface to the flight subsection

| Signal | Proposed AT32 pin | Physical QFN48 pad | Behavior |
|---|---|---:|---|
| SPI2_SCK | PB13 |26| Shared non-gyro SPI; per-device speed/mode |
| SPI2_MISO | PB14 |27| Flow output / shared bus input |
| SPI2_MOSI | PB15 |28| Controller output |
| PMW_CS_N | PA8 |29| Active-low selection; external pull-up |
| PMW_RESET_N | PB9 |46| Reset control; external pull-up |
| PMW_MOTION_N | PB3 |39| Motion interrupt input |
| I2C2_SCL | PH2 |35| Open drain; pull-up to 2.8 V |
| I2C2_SDA | PH3 |23| Open drain; pull-up to 2.8 V |
| TOF_DOWN_XSHUT | PC14 |3| Open drain; pull-up to 2.8 V |
| TOF_FRONT_XSHUT | PC15 |4| Open drain; pull-up to 2.8 V |

Pin allocation derives from the companion flight review and must be checked again in the complete schematic. The AT32 datasheet's specified digital input threshold permits 2.8 V high levels with the FC powered at 3.3 V. Disable internal 3.3 V pull-ups on this bus. PC14/15 must respect their backup-domain drive limit. Normal-powered logic compatibility does not prove safe power-off sequencing or lack of backfeed; check the complete design's startup, shutdown, USB-only and brownout cases [4].

The controller must initially hold both XSHUT signals low, then enable one ranging device at a time and assign distinct addresses before normal acquisition if the optional head is fitted. The default 7-bit address is 0x29; do not confuse it with ST's shifted 0x52 notation. Configure ST's 2V8 I/O mode [3].

J501 pad order is1=2.8 V,2=GND,3=SCL,4=SDA,5=unused GPIO1,6=front XSHUT. Pin5 is deliberately unconnected at the host in this revision. The existing remote-head PCB can retain its optional interrupt pad without using it. No remote bus pull-ups are fitted.

## Counts for four boards

- 4 PMW3901MB-TXQT sensors and 4 matched L214-ZSZ lens assemblies.
- 4 VL53L1CXV0FY/1 downward sensors.
- 4 each of the two sensor regulators.
- 0 remote front heads by default. Enabling the front option adds 4 more ToFs and 4 remote head PCBs.

The value-level BOM is in `sensor-bom.csv`. Passive manufacturer part numbers, effective capacitance under bias, package height and lens supply/assembly process are still open. Nominal capacitance alone is not a purchasing specification. This subsection is therefore not a complete priced BOM.

## Files and verification

`whoop-aio-a4-sensors.kicad_sch` is the connected native schematic. Local symbol and footprint tables make it portable. `Whoop_Sensors.pretty` includes a newly drawn PMW land pattern and front solder pads. Other footprint snapshots come from the installed KiCad libraries and retain their library license. No Bitcraze board artwork or circuit files were used.

KiCad 10.0.8 ERC reports zero violations. The exported netlist was compared with the design contract: 101 board-symbol pins checked, zero mismatches. Reports are under `reports/`. This is a schematic connectivity check, not full-main-board ERC, PCB DRC, routing validation or hardware evidence. No sensor PCB was laid out here. The existing separate remote-head project has its own, narrower validation scope.

## Required before release

1. Complete native main-board integration and remove IF1 as a separate boundary in the unified design.
2. Resolve PMW LED_N treatment, exact lens procurement and optical solder/assembly process.
3. Check PMW supply ramp, noise, minimum voltage, sequencing and restart over the complete battery/USB range.
4. Verify all passive selections and the proposed PMW paste apertures with the assembler; verify land pattern orientation independently before placement.
5. Keep the underside flow lens and both ToF optical windows unobstructed by battery, strap, frame or coating.
6. Implement and validate the direct Betaflight drivers, per-device bus modes, scheduling, range validity, timestamp alignment and optical-axis transformations.
7. Bench-test with moving textured targets, changing height and attitude, poor texture/light, bad ranges and sensor disconnects before using measurements for flight control.

The flight IMU and optical sensor orientation must be calibrated against the physical FRONT arrow. The arrow alone does not set firmware alignment. Flow supplies image motion; height and rotational correction are required to infer horizontal speed. Invalid data must not become a valid zero-speed reading.

## Primary sources

[1] PixArt PMW3901MB-TXQT manufacturer datasheet, Rev 1.40, 28 Jan 2019, manufacturer document hosted by Bitcraze: https://wiki.bitcraze.io/_media/projects:crazyflie2:expansionboards:pot0189-pmw3901mb-txqt-ds-r1.40-280119.pdf

[2] Texas Instruments TPS7A02 datasheet and exact part listings: https://www.ti.com/lit/ds/symlink/tps7a02.pdf ; https://www.ti.com/product/TPS7A02/part-details/TPS7A0220PDBVR ; https://www.ti.com/product/TPS7A02/part-details/TPS7A0228PDBVR

[3] STMicroelectronics VL53L1X, DS12385 Rev 8: https://www.st.com/resource/en/datasheet/vl53l1x.pdf

[4] Artery AT32F435/437 V2.30, 23 Mar 2026, QFN48 pin table and Table 36 input thresholds; primary URL and audited allocation in the sibling `flight/` source register.

Sources checked 4 December 2026. Manufacturer PDFs are referenced, not redistributed in the delivery archive.
