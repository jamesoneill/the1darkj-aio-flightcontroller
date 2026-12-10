# AIO Rev A4 — shared-camera AI engineering subsection

**4 December 2026 · four-board prototype target · production release blocked**

The source review supports keeping the **STM32N657Z0H3Q in its 8 × 8 mm VFBGA142 package**, provided the external boot memory operates in **quad mode**, the camera uses the specific pin allocation below, and the pixel-clock/BOOT1 conflict is handled. It does **not** support simultaneous eight-bit parallel capture and an eight-bit/octally operated flash bus in this package. No optional PSRAM footprint is committed.

Two connected native KiCad engineering subsections have been made: the shared analogue camera tap/decoder and a 1S-compatible auxiliary buck with a prototype quad-NOR connection. The full N6 circuit, complete rail sequencer, board routing and system firmware remain open. These files must not be sent for manufacturing as a complete AIO.

## Files and their exact scope

| File | What is in it |
|---|---|
| `native/vision-capture.kicad_sch` and matching PDF | THS7314 filtered camera branches; TMUX1072 AI-only isolation; TVP5150AM1 pin-accurate decoder, references, reset pulls, I2C and camera signals; default-disabled pixel-clock gate. |
| `native/vision-power-memory.kicad_sch` and matching PDF | TPS62823 1.8 V reference buck from the filtered cell rail; prototype 32 MiB quad flash connection. The sequencer is an explicitly external boundary. |
| `n6-pin-allocation.csv` | 32 non-conflicting N6 signal assignments, with actual VFBGA142 ball, GPIO, alternate function, I/O domain and source. |
| `n6-power-ball-review.csv` | 45 reviewed power, ground and system balls; proposed rail groups and ST decoupling guidance. This is not a finished N6 supply circuit. |
| `vision-connection-table.csv` | Pin-to-net connections actually generated for the native subsections. |
| `vision-key-parts.csv` | Key ICs and concrete regulator passive candidates, with four-board quantities and lifecycle/selection status. |
| `vision-bom.csv` | All 58 subsection references; exact IC candidates and explicit provisional/unselected items. This is not the whole-AIO purchasing BOM. |
| `source-register.csv` | Primary references, dates, sections, source URLs and local hashes. |
| `verify_native.py`, `verification.json` | Independent checks of actual KiCad-exported netlists and pin data. |
| `release-status.csv` | Completed work and hard release gates. |
| `sources/` | Working copies of manufacturer documentation and extracted text; exclude these third-party full documents from a redistributed design bundle. |

`build_vision.py` reproduces the native sheets and connection tables. The two schematics are standalone engineering worksheets with named boundaries. They are **not** connected through a fabricated board, an N6 symbol or a top-level AIO schematic. Local symbol definitions and footprint snapshots make the worksheets reviewable without relying on a third-party downloaded symbol.

## 1. The small N6 package works only with a constrained interface choice

In ST DS14791 Rev 11, camera data bit D5 is available on **PN9 / G14** in VFBGA142. The other D5 alternatives are not bonded in this package. PN9 is also **XSPIM_P2_IO5**. None of the complete XSPIM_P1 memory port is bonded in VFBGA142. Consequently, octal operation on P2 would consume the only camera D5 pin. This was a real interface conflict in the earlier broad architecture, not a routing preference. [S1]

The revised allocation is:

| Camera signal | N6 GPIO | Ball | Function | Supply domain |
|---|---|---|---|---|
| D0 | PA9 | P11 | AF9 | VDD |
| D1 | PA10 | R11 | AF9 | VDD |
| D2 | PC8 | A8 | AF9 | VDDIO4 |
| D3 | PC9 | B8 | AF9 | VDDIO4 |
| D4 | PB0 | C14 | AF9 | VDD |
| D5 | PN9 | G14 | **AF10** | **VDDIO3** |
| D6 | PB6 | D15 | AF9 | VDD |
| D7 | PB7 | E12 | AF9 | VDD |
| Pixel clock | PA6 | P13 | AF9; also BOOT1 | VDD |
| HSYNC | PF4 | K1 | AF9 | VDD |
| VSYNC | PB4 | L14 | AF9; replaces NJTRST | VDD |
| Optional field indication | PF2 | L1 | GPIO input | VDD |

VDD, VDDIO3 and VDDIO4 are proposed as **3.3 V** so that all of the TVP5150's 3.3 V digital outputs, including D5 on the memory I/O bank, are compatible without a data-bus level translator. The correct N6 I/O voltage-range settings must still be implemented. Setting the flash bank to 1.8 V while leaving D5 directly connected would be an electrical error. [S1, S2, S4]

Quad NOR uses P2 clock PN6/G15, CS PN1/D14 and data PN2/H15, PN3/K15, PN4/E14 and PN5/F15. These six assignments do not collide with the camera. ST UM3234 Rev 5 explicitly boots serial NOR through XSPI1 mapped to port 2, using legacy single-line SPI: **0x0B, 24-bit address, eight dummy clocks**. It is therefore unnecessary to use octal memory for initial boot. The application may configure quad transfers after its first-stage bootloader runs. [S1, S3]

An optional second serial memory on a shared quad bus would need its own software/transaction arbitration, voltage and boot review. This revision does not claim that a 16 MiB PSRAM has been selected, benchmarked or laid out. Removing its committed footprint preserves the lean first build without removing the requested nonvolatile model storage.

## 2. BOOT1 and the video clock need real isolation

The available camera pixel-clock input is **PA6**, which is also the N6's **BOOT1 strap**. It must not be allowed to see an uncontrolled decoder clock while boot mode is sampled. TI's decoder reset documentation includes a reset-state table in which SCLK remains an output; it cannot safely be treated as a passive pull-down strap. [S1, S2, S4]

The native capture sheet places **SN74LVC1G125DCKR** between decoder SCLK and N6 PA6. Its active-low output enable has a 10 kΩ pull-up to **3V3_AI_MAIN**, so the buffer starts disabled. PA6 has its own 10 kΩ pull-down. N6 PE3 controls `CAM_CLK_DISABLE`; firmware may bring this signal low only after boot and camera configuration. The buffer's supply is the N6 main I/O supply and its documented Ioff protection is useful during partial-power conditions. [S7]

Reset timing still needs to be proven with hardware. In particular, warm reset, watchdog reset, brownout, debug reset and the transition from running capture must all return PA6 to a valid boot strap before boot selection. The provided circuit is a candidate solution with the correct default intent; an oscilloscope trace of reset, OE and PA6 is a release requirement. No claim is made that adding the gate alone proves every reset corner case.

## 3. Shared analogue camera: one termination, separate outputs

The camera enters `CAM_CVBS`, which has **one 75 Ω termination**. Two small AC-coupling capacitors feed separate channels of the **THS7314D**, whose input treatment includes sync-tip clamping and a video low-pass filter. The chip remains powered by `3V3_VIDEO` whenever pilot video is required. [S5]

Channel 1 drives the pilot OSD branch through a 75 Ω source resistor. The sheet already includes the corresponding local 75 Ω load at `PILOT_TO_OSD`; the OSD sheet must not add a duplicate termination. OSD-specific input coupling and the selected OSD/VTX circuitry remain outside this subsection.

Channel 2 drives the AI branch. That branch passes through a **TMUX1072RUTR** switch supplied only from the AI auxiliary rail. With the switch unpowered, its I/O remains high impedance according to its specification. The switch is never inserted into the pilot path. Its default pull-up on `AI_TAP_DISABLE` keeps the AI path disconnected until the decoder is ready. [S6]

The TVP input must be attenuated properly. TI specifies a maximum 0.75 V sync-to-chroma amplitude and shows 37.4 Ω/37.4 Ω termination components, followed by a 0.1 µF coupling capacitor. Here, the THS's gain of two is followed by a 75 Ω source resistor, the switch resistance, and the two 37.4 Ω resistors. For a nominal 1 Vpp terminated camera signal and a typical 6 Ω switch resistance:

`2 × 1 V × 37.4 / (75 + 6 + 37.4 + 37.4) ≈ 0.480 Vpp`

That is an engineering calculation of the proposed network, not a measured level. The actual camera's chroma peak, sync amplitude, source impedance, the switch variation and the decoder AGC response must be checked. A passive Y-split with two 75 Ω loads on the camera is not equivalent to this circuit. [S4, S5, S6]

The pilot path has no N6 firmware dependency. Powering the AI off should leave its termination, video buffer and OSD branch intact. Proving this needs comparison of pilot video with AI running, off and reset, including transient conditions. A short or supply fault in shared analogue circuitry is not claimed to be harmless merely because there are separate buffer outputs.

## 4. Decoder reset, reference clock and video mode

The TVP5150AM1IPBS has 3.3 V I/O and separate 1.8 V digital, PLL and analogue supplies. The native sheet includes the correct pins, local bypassing, the two reference capacitors to ground and the reference-to-reference capacitor from TI's application circuit. Its unused second analogue input is coupled to ground. [S4]

`PDN=0` and `RESETB=0` is a **reserved state**. The reset defaults therefore use PDN pulled high and RESETB pulled low. TI requires at least 20 ms after supplies become valid before the reset operation, a reset pulse at least 500 ns long, and at least 200 µs after releasing reset before I2C activity. The I2C bus must not toggle during this reset sequence. The chosen dedicated N6 I2C4 bus helps enforce that rule. [S4]

YOUT7/I2CSEL has a 10 kΩ pull-down, selecting TI's B8h eight-bit bus address, i.e. **7-bit 0x5C**. The default disabled interrupt output has its required 10 kΩ pull-down. Discrete sync and optional odd/even field indication are exposed in addition to the eight-bit data bus. [S4]

The exact **14.31818 MHz** crystal is an open BOM item. Its total frequency error must satisfy the decoder's ±50 ppm limit, including initial tolerance, temperature, aging and load error. The crystal load capacitors remain explicitly **TBD**. An Abracon ABM8 family envelope was examined, but a common ±20 ppm initial/±50 ppm stability part must not be assumed to meet a ±50 ppm total limit. No crystal ordering code is falsely marked approved. [S4, S14]

The decoder supports BT.656 and discrete-sync output, but the STM32 capture pipeline has not been exercised with this decoder. PAL/NTSC interlaced fields, field order, blanking, byte order, frame assembly and any deinterlacing/cropping remain firmware and bench gates. Pin compatibility does not demonstrate a working vision model.

## 5. Power architecture is a hard release gate

The N6 `Q` package includes an internal SMPS. ST's current hardware guide recommends a sequenced **main group** and **auxiliary group**. Main VDD and VDDA18AON become valid first, with PDR_ON tied to VDDA18AON. After N6 PWR_ON asserts, auxiliary rails may start. During shutdown the auxiliary rails require active discharge and must fall below 0.6 V before the main group is allowed below its operating limits. VDD/VDDA18AON timing and relative voltage limits apply as well. [S2]

The native power sheet demonstrates **TPS62823DLCR** as a candidate 1.8 V auxiliary source directly from the filtered 1S rail. It accepts 2.4–5.5 V, is rated for 3 A, and offers low quiescent current, enable, power good and output discharge. The selected reference values are 470 nH, two 10 µF output capacitors, a 200 kΩ/100 kΩ feedback divider and 120 pF feed-forward capacitance. These are based on TI's specified operating range and application guidance; stability with all distributed loads/capacitance is still unproven. [S8]

For the N6 internal SMPS, ST additionally specifies a 1 µH inductor with sufficient saturation current and low DCR, a 2 Ω/2.2 nF snubber, four 15 µF core-output capacitors, per-ball core capacitors, input bulk and a 4.7 µF V08CAP capacitor. These occupy significant area. They have **not** been silently omitted from a claimed complete circuit: the N6 supply stage itself is expressly not in the native sheet. [S2]

The sequence cannot be reduced to a single FC-controlled switch feeding every N6 rail. FC `AI_EN` should request the power-state transition through a correctly designed sequencer. The optical-flow sensor, downward range sensor, flight MCU, IMU and ELRS must remain powered independently.

For comparison, ST's external-core-regulator note specifies roughly 0.81/0.89 V core operating points, tight ripple/transient requirements and a regulator rating of at least 2 A. A generic 0.8 V regulator is not sufficient evidence of compliance. The external-core option has not been selected over the internal SMPS. [S12]

The THS7314's typical 16 mA quiescent draw at 3.3 V is about 53 mW, and TI quotes about 115 mW typical for the decoder. Their arithmetic sum is already about **168 mW before video output load, N6 computation, flash and converter losses**. The former whole-AI 0.3–0.8 W target is not validated. ADA4430-1 is an attractive lower-power video-filter candidate, but its input bias treatment is not a verified drop-in replacement for the unspecified camera, so it remains an optimization candidate. [S4, S5, S13]

## 6. Memory lifecycle and reset mode remain blocked

**W25Q256JVEIQ** is a real 3.3 V, 256 Mbit/32 MiB quad NOR with an 8 × 6 mm WSON envelope. Its 0x0B command and default three-byte address behaviour match the N6 BootROM protocol in principle. Its actual protocol/boot operation on this board has not been demonstrated. [S3, S9]

However, the manufacturer's current product page marks this exact IQ ordering code **not recommended for new design**. The older 2025 selection guide did not expose that change. The native sheet therefore labels it **prototype only** and production memory selection remains blocked. Winbond W25Q256JVEAQ is listed in mass production, but the available product page is not a substitute for the grade-specific datasheet, exact command/default review and sourcing review. It is an alternative candidate, not an approved drop-in. [S10, S11]

For any approved memory, keep BootROM-compatible FSBL images in the first 16 MiB. Prefer dedicated four-byte read opcodes when addressing the upper half; do not leave the flash in global four-byte or QPI mode across an MCU-only reset. The eight-pad package lacks a separate reset pin, so warm-reset compatibility requires deliberate software and hardware testing. A verified programming loader and model-update/recovery scheme are still needed.

## 7. FC guidance link and debug boundaries

The N6 pin table assigns UART4 TX to **PA0 / R14 / AF8**, and RX to **PA1 / P14 / AF8**. The flight subsection assigns USART3 PB10 as `FC_AI_TX` and PB11 as `FC_AI_RX`. Cross-connect through a power-off-safe interface:

- `FC_AI_TX` → isolation → N6 `AI_UART_RX`.
- N6 `AI_UART_TX` → isolation → `FC_AI_RX`.

The buffers/isolation, their enable defaults and their behaviour during the N6 main/aux transitions are not yet implemented. Directly driving an unpowered N6 input from the always-on FC rail is not approved. Debug pads similarly must not let the probe supply the N6 inadvertently. Use two-wire SWD, because PB4 is assigned to camera VSYNC and no longer available for full JTAG NJTRST.

## 8. Mechanical implications

| Part | Verified physical envelope or current status |
|---|---|
| STM32N657Z0H3Q | 8 × 8 mm, maximum 1.0 mm height, 0.5 mm pitch VFBGA142. |
| TVP5150AM1IPBS | TQFP32; 5 × 5 mm nominal body, maximum 7.10 × 7.10 mm overall lead span, maximum 1.20 mm height. |
| THS7314D | SOIC8, about 4.9 × 3.9 mm body and 6 mm lead span; consumes more area than a single video filter. |
| TMUX1072RUTR | 2.0 × 1.7 mm UQFN12; exact land pattern not yet committed. |
| SN74LVC1G125DCKR | SC70-5, approximately 2.0 × 2.1 mm including pins. |
| Prototype quad NOR | 8 × 6 mm WSON; production ordering code open. |
| TPS62823DLCR | 2.0 × 1.5 mm VSON-HR8 plus its inductor and capacitors. |
| Decoder crystal | Frequency and error requirement fixed; exact component and load values open. |

These sizes do not establish that the combined AIO fits in 33 × 33 mm. The N6 escape, decoupling, high-speed buses, motor power copper, RF separation and underside flow optics all require real placement/routing proof. No extra scene-camera optical aperture is required because this design taps the existing forward analogue camera.

## 9. Verification and release state

The generated native files are parsed and exported by KiCad 10.0.8. Actual exported nets are checked independently for the TI pin assignments, decoder data-bit order, analogue branch topology, clock/strap gate, flash pins and buck connections. N6 ball assignments are checked against the VFBGA142 column of the downloaded ST table, with wrapped PB4/PB5 rows separately reviewed. The final run passed 126 scoped assertions. For a bundle without full manufacturer documents, the verifier uses `n6-primary-ball-extract.csv`; the source register retains the original PDF hash.

The stand-alone sheets retain visible ERC findings at their unfinished power/MCU boundaries. At the final review there are **7 power-input errors and 10 boundary warnings in capture**, and **3 power-input errors, 1 absent-MCU-clock-driver error and 4 boundary warnings in power/memory**. No exclusion markers or fictitious power drivers were added to turn these into a false clean whole-board result. There is no PCB DRC because this subsystem has not been placed or routed.

Manufacturing release requires closure of the memory/crystal selections, complete N6 and FC power sequencing, UART/debug isolation, a unified schematic and ERC, real 33 mm placement and routing/DRC, firmware capture/boot/flow integration, and bench measurements. None of the four main AIO boards has been fabricated or flown from these files.

Primary references are indexed in `source-register.csv`; bracketed source IDs in this document map to those exact URLs and revisions.
