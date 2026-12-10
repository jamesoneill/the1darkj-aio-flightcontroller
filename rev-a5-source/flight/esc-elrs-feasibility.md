# ESC and integrated UART ELRS — source review and open release gates

**These circuits are not present as validated blocks in the FC/IMU subsection.** They remain required on the main AIO. This note records the exact reference designs inspected and the engineering conclusions, so a later schematic does not silently substitute unrelated hardware.

## 1S ESC direction

Retain **EFM8BB51F16G-C-QFN20** as the ESC MCU candidate, one per motor. Silicon Labs lists this16 KiB QFN20 ordering code and a normal VDD operating range of **1.8–5.5V**. This is materially different from the older EFM8BB10/21 used in tinyPEPPER. A battery-referenced BB51 can drive a complementary P-channel high-side / N-channel low-side bridge on a standard4.2V-maximum 1S cell without applying 4.2 V to a 3.6 V rated MCU supply. See [Silicon Labs datasheet, ordering p3, operation p20 and I/O p32](https://www.silabs.com/documents/public/data-sheets/efm8bb51-datasheet.pdf).

The preferred topology to develop is therefore:

- BB51 VDD follows the cell through the properly decoupled ESC supply path, remaining inside its operating and transient limits.
- Three P-channel high-side MOSFETs have sources at BAT+; three N-channel low-side MOSFETs have sources at ground. Both gate types need defined off states through reset/brownout and correctly bounded transitions.
- The P-channel off gate level tracks its source because its controller supply tracks the same battery. Do not put the ESC MCU on fixed 3.3 V while retaining a direct P-channel high-side gate circuit whose source can be 4.2 V.
- Back-EMF sensing, virtual-neutral scaling, gate resistors, pull resistors, decoupling, programming access and firmware dead time must be designed as one circuit.

Bluejay's BB51 layout A agrees with the polarity of this topology: P1.0/1.2/1.4 are active-high low-side PWM; P1.1/1.3/1.5 are active-low commutation outputs. DShot is P0.5, and back-EMF/neutral inputs occupy P0.1–P0.4. This establishes a compatible logical pin/polarity starting point, **not an already validated ESC schematic or firmware image**. The exact gate delays/dead-time build cannot be chosen from a product's firmware filename alone. Source: [Bluejay BB51 layout A](https://github.com/bird-sanctuary/bluejay/blob/0368d114b72f3939ea49c671b199bf0d13d9079d/src/Layouts/BB51/A.inc), GPL-3.0-or-later file header.

### What the open reference proves and what it does not

[tinyPEPPER](https://fishpepper.de/projects/tinypepper/) is an actual published 1S four-in-one ESC. The inspected repository commit is `bf62c6cb189f7c47af3f74e92bf46a44e15586e6`; `single_esc.sch` uses EFM8BB21, IRLML6244 N-channel and IRLML2244 P-channel MOSFET symbols. Its designer explicitly documents the problematic older MCU direct-cell supply and warns that simply substituting a 3.3 V regulated MCU rail prevents correct high-side turn-off. Its published 4.3 A continuous claim is a property of that reference's particular hardware/test conditions, not a rating for our board.

Its files use **CERN Open Hardware Licence v1.2**. Preserve attribution and comply with the source/release obligations if deriving hardware from it. No tinyPEPPER nets or circuit blocks have been copied into the supplied FC/IMU schematic; the files are cached for reference only. We should not transfer its old MCU supply problem or its claimed current rating into the new design.

Modern manufacturer products such as [BETAFPV Matrix 1S](https://betafpv.com/products/matrix-1s-brushless-flight-controller) document BB51/Bluejay use, so this is a commercially used combination. They do not provide a licensed, fully inspected ESC netlist that can be treated as our own qualified reference.

### Remaining electrical blockers

The exact MOSFETs remain unselected. Required evidence includes RDS(on) at the **minimum loaded** cell voltage, gate charge and switching loss at the chosen PWM rate, gate-drive strength, body-diode/dead-time losses, phase-current temperature rise, copper/via thermal paths and drain/gate transients. A threshold-voltage number is not an adequate conduction specification. **5A per channel remains a target, not a continuous rating.** No minimum loaded cell voltage is yet released for the complete AIO.

BB51's input-high requirement is 0.7×VDD, or 2.94 V at 4.2 V. Artery's general loaded output-high guarantee is VDD−0.4V; nominal 3.3 V signalling therefore needs a real interface-margin review rather than an assumption. The very light DShot input load will differ from the datasheet's loaded test, but that alone is not a formal worst-case guarantee. All four assigned AT32 motor pins have 5 V tolerant digital use; PA3/PB1 must remain in the appropriate digital mode. Verify the bidirectional turnaround, pull-ups, edge rate, both devices' powered-off limits and battery transients. A qualified translator/pull-up arrangement may be needed; no such circuit is yet drawn.

Also validate cold start, desynchronization recovery, active-brake/regeneration rail rise, locked-rotor current, thermal behavior and C2 programming before replicating a working channel four times. The battery reservoir capacitor complements this work; it does not establish a current rating.

## Integrated UART ELRS reference

The FC endpoint is fixed: **USART1 PA9 TX / PA10 RX**, CRSF serial. The radio stays independent of the flight firmware and is integrated on the same main PCB; this is not SPI ELRS and does not require a separate receiver board in the final aircraft.

Two primary open sources were inspected:

| Reference | Identified contents | Status for our design |
|---|---|---|
| [Official ExpressLRS RX_Nano](https://github.com/ExpressLRS/ExpressLRS-Hardware/tree/98b4ce0eea727e9da4fd2483aed0ebae0b6561d8/PCB/2400MHz/RX_Nano) | Nano receiver v1.0–1.2 Gerbers, schematic image, EasyEDA link, SX1280 reference parts, 18 × 11 mm finished-board claim | Useful architecture/RF reference; root hardware reuse license was not identified in this snapshot; do not treat public files as automatically licensed |
| [AnyLeaf single-radio receiver](https://github.com/AnyLeaf/elrs-hardware/tree/7302cdf9603394e0e5582ab852437479b31553e1) | Native KiCad schematic/PCB, production BOM, ESP8285, radio, SE2431L front end and dual antenna arrangement | Complete inspectable hardware under MIT; retain AnyLeaf copyright/license when reusing substantial portions |

AnyLeaf's README calls its radio SX1280; the inspected native schematic/BOM identifies **SX1281**, with DigiKey property `SX1281IMLTRTTR-ND`. That discrepancy must be resolved against the exact firmware/hardware target and the intended RF BOM. Do not silently change SX1281 to SX1280 or remove the front end while retaining the same RF matching and firmware assumptions.

For the low-power AIO, a single antenna and simple radio front end are a reasonable direction, but removing AnyLeaf's diversity/LNA/PA is a new receiver design requiring RF layout and target validation. The exact radio BOM, ESP/radio GPIO allocation, firmware target, crystal, matching, antenna keepout and conducted/RF sensitivity tests remain open. No final integrated-ELRS schematic or released footprint area is asserted here.

The FC/IMU design files contain no copied AnyLeaf or official ELRS circuit blocks. Full reference source files and license snapshots are under `sources/`; they can be excluded from the delivery archive while keeping this provenance note and URLs.
