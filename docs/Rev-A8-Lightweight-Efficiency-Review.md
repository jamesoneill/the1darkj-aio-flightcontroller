# the1darkj WHOOP AIO · Rev A8 — lightweight / low-power engineering pass

**Date:** 2026-12-05 · **Status:** ENGINEERING DEVELOPMENT ONLY, NOT FOR PCB FABRICATION.

## Non-negotiable features preserved

Single 1S Li-ion supply; independent Betaflight FC, four brushless ESC channels, UART ELRS, integrated GNSS receiver with separately mounted sky-facing antenna (the u-blox module itself is only **0.06g** per its product summary), the existing analogue camera feeding both FPV VTX and an AI decoder, integrated STM32N6 AI with model storage (still incompletely wired), downward PMW3901 optical flow and VL53L1X ToF, optional unpopulated forward ToF. Keep the **the1darkj** logo and FRONT arrow. Four flight-controller prototypes remain the proposed initial production quantity, **not yet ordered**.

## Design modifications committed in A8

1. **Added real schematic 5V/3V3-selectable camera supply:** on sheet `integrated/09-analogue-video.kicad_sch`, `J901` now receives `CAM_PWR_SELECTED` rather than directly receiving `+5V_VIDEO`. Populate **R905** for 5V (factory-default) or **R906 + FB903 + C903 + C904** for an explicitly rated 3.3V camera. The 3.3V option is DNP by default and adds **no parts to the default build**. **NEVER FIT R905 and R906 together** or the 5V and 3V3 rails will be shorted. The 3V3 branch derives from the regulated flight rail and must pass transient/noise/current-headroom qualification before use. Pilot-video capture must remain intact when AI is off.
2. **Host-tested power-state policy:** `firmware/eco_power.c/.h` outputs *requests* for an independently sequenced AI/decoder power branch. It explicitly preserves pilot video, receiver, FC and downward sensing even if AI is disabled, unready, the battery is weak or radio status degrades. Decoder capture requires both power-good and AI-boot-ready. **The external power sequencer, actual load switches, back-power isolation and embedded driver are still missing.** This is software-contract testing only; do not connect signals directly to N6 rails.
3. **PCB mass trade-study:** the **existing 40 × 40 × 0.8mm, six-layer mechanical-only design is retained**, with refreshed A8 styling and design manifest. Mass is calculated from laminate volume, assumed copper coverage and density; it is not measured. The 36mm candidate is only a sensitivity comparison. No frame or electrical layout has been proven to fit at 36mm.
4. **Power trade-study:** added editable `optimization/inputs.json`, deterministic `estimate_a8.py`, and scenario CSVs. This models the actual *strategy* (5V camera vs rated 3V3 camera, AI enabled vs disabled), not demonstrated energy savings.
5. **Automated regression:** `python3 validation/run_a8.py` checks the legacy A7 generator/test suite, builds the new camera strapping, tests the independent power-mode state machine exhaustively over 128 input combinations with UBsan, and verifies mutually exclusive fitted camera links in the default BOM.

## Power example — **illustrative**, not measured

Default example: motors/propulsion draw **12 W** (assumed), 3V3 and 5V converters each **88%** efficient (assumed), dedicated AI conversion **82%** (assumed); other unmeasured loads and assumptions in `optimization/inputs.json`. Sources: the manufacturer C03 camera figures are **5V × 100mA = 0.500W**, **3.3V × 120mA = 0.396W**; TI quotes **115mW** typical for TVP5150 decoder; u-blox quotes around **30mW** GNSS at 3V (2 constellations). Remaining AI/ELRS/flight/VTX/flow loads are explicitly engineering estimates.

| Modelled flight case (12W propulsion) | Battery-input watts | Difference from standard AI-on, 5V camera |
|---|---:|---:|
| Standard: AI ON, 5V camera | 14.944W | baseline |
| AI ON, 3.3V-rated camera, alternate strap | 14.826W | –0.118W |
| AI OFF, 3.3V-rated camera | 13.893W | –1.051W |

**AI OFF means no vision inference** and must only be used in a mode where AI is not needed for navigation. Image decoding and NN capture are not required for normal pilot-controlled FPV. A different camera model may have different 3.3/5V consumption or not be safe at 3.3V. Camera must be positively identified before selecting the alternate power strap. A common example is the BETAFPV C03; the user has not yet confirmed the installed camera model.

## Board material mass model — **not assembled-board mass**

Approximate material masses (FR4 1.85g/cm³, Cu 8.96g/cm³, outer 35µm at 40% copper fill, inner 18µm at 55%, +0.1g allowance for surface/mask, 4 × 3.0mm clearance holes):

| Board target | Modelled bare material mass | Physical/engineering status |
|---|---:|---|
| 40 × 40 × 0.8mm, six layers | ~3.18g | Existing unrouted mechanical envelope |
| 36 × 36 × 0.8mm, six layers | ~2.59g | Potential ~0.60g saving if full fit and routing proven |
| 33 × 33 × 0.8mm, six layers | ~2.18g | Legacy target, high packaging risk |

**Missing from the mass model:** every assembled IC, ESC FET, regulator/inductor, solder, potting/protection, antenna, cables, camera, VTX, battery, motor, frame/guards and screws. Copper fill/thickness, stack-up and outline machining remain unapproved. The 0.8mm target is already thin; further thinning may damage mechanical stiffness and power/RF integrity. Standard 6-layer manufacturer feasibility is not verified for this exact HDI/BGA stack.

## Mechanical/endurance priorities (highest impact first)

1. **Total thrust per electrical watt at actual flight weight:** bench-test the motor/prop combinations, at 2.9–4.2V including Li-ion droop, normal hover and rapid changes. A propeller/motor efficiency improvement affects the dominant power load; copper/regulator changes are smaller unless something is unusually wasteful.
2. **Battery mass vs discharge:** Vapcell K10 14500 roughly 22g/3.7Wh/8A continuous versus Molicel P30B 18650 up to 47g/10.8Wh/36A. These are *alternative airframe loadouts*, not cells to stack. Do not use a heavy spring holder if a safely assembled, removable or tabbed battery/connector can be validated; protect against shorts and pack damage. A 14500 may be current-limited with high-thrust props; an 18650 likely needs larger props/airframe than a standard 75mm whoop.
3. **Keep the sensors lean:** one downward ToF + one PMW3901 optical-flow assembly, not six ToFs; no front sensor in the base BOM.
4. **Independent power control:** AI/decoder off unless specifically needed; low-power standby/stop under ST sequencing guidance, and no FC/battery-video side effects. GPS power saving only when not needed for navigation.
5. **Footprint and interconnect reduction:** soldered motor pads, no decorative LEDs, short regulated power paths, minimal cable/antenna lengths consistent with RF and noise constraints, no unnecessary battery holder. Preserve 220µF low-ESR bulk cap at motor/battery input until scope waveforms prove a reduction safe.
6. **ESC optimisation:** the original BB51+discrete MOSFET design is only a starting point. Measure phase losses and heat across Li-ion voltages, compare PWM settings at equal thrust and verify continuous current; **not** rated at 5A yet. A fully integrated 3-phase bridge may look physically smaller but has other current/Rds(on)/Bluejay-compatibility trade-offs.

## Measured production acceptance targets (to be defined and collected)

Before selecting four final production prototypes, measure **AIO mass to 0.01g**, all-up mass, GPS and ELRS range with VTX/ESC active, 1S cell sag, motor current, hover watts, grams-of-thrust per watt, converter efficiency at actual loads, heat, 3.3V camera video noise and optical-flow quality, and AI-enabled vs AI-off current. Do not infer flight time from mAh alone. Compute useful endurance only from actual logged discharge energy and power under equivalent conditions.

## Fabrication hold remains in place

A7's seven missing interface contracts remain: SX1280/ESP8285 ELRS and RF/antenna network, full N657 CPU/power/sequencer/flash/camera capture paths. Unresolved footprints persist; **there is still no electrically routed PCB, native integrated KiCad ERC/DRC, firmware build for the target, or physical prototype**. The A8 power-model and host-code checks are not substitutes for those gates. **NO GERBERS, NO PCBA ORDER, NO PRODUCTION RELEASE.**

## Vendor references

- BETAFPV C03 camera: https://betafpv.com/products/c03-fpv-micro-camera
- TI TVP5150AM1 video decoder: https://www.ti.com/product/TVP5150AM1
- TI TPS63802 regulator: https://www.ti.com/product/TPS63802
- TI TPS61023 boost: https://www.ti.com/product/TPS61023
- u-blox MIA-M10 series product summary: https://content.u-blox.com/sites/default/files/documents/MIA-M10_ProductSummary_UBX-21008851.pdf
- ST STM32N6 power management: https://www.st.com/content/st_com/en/technical-documents/an6000-how-to-build-the-discrete-power-supply-for-stm32n6-mcus-stmicroelectronics_asset/chunk-002-topic-an6000-powermanagement.html
- JLCPCB manufacture capabilities: https://jlcpcb.com/capabilities/Capabilities
- Vapcell K10: https://www.vapcell.co.uk/vapcell-k10-14500-1000mah-8a-3-7v-battery-button-top
- Molicel P30B: https://www.molicel.com/product/inr-18650-p30b/
