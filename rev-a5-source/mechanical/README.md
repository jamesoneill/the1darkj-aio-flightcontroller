# WHOOP AIO · Rev A4 / P1 · mechanical and orientation study

**Branding update, 5 December 2026:** exact lowercase `the1darkj` is centred on the top silkscreen at (16.5, 14.2) mm, below the revision text, with 1.4 mm text height. The native board, plots, renders and review-sheet heading include this branding. This artwork update does not change the electrical design or release status.

**Status: mechanical template for design review. Not an electrical PCB and not for fabrication.**

This package makes the proposed front direction, pad accessibility, mounting grid and appearance concrete in native KiCad. It contains no routed electrical circuit. All component placement, thermal/current capacity, RF performance, impedance, mass, firmware and full-system fit remain unproved. Do not order this board as a functioning flight controller.

## What is implemented

- A native KiCad 10 board, with a 33 × 33 mm rounded outline and 25.5 × 25.5 mm mounting grid, both **packaging targets**.
- Four 3.00 mm NPTH mounting holes, also a **target pending grommet selection**. The 5.5 mm hardware circles are mechanical allowances, not a selected grommet specification.
- A prominent physical silkscreen arrow pointing toward the camera edge. A second arrow is readable from the underside and points toward the same physical edge.
- A black solder-mask, white silkscreen, ENIG-colour presentation. These are appearance choices; the production stackup/finish must still be agreed with the assembler.
- Provisional camera, optional forward-ToF, battery and four motor solder-pad banks. These are **netless placement proposals**, not circuit connections.
- Clear `BAT+`, `BAT−`, `1S`, `WHOOP AIO`, `REV A4 / P1`, and a serial marking field. For four prototypes, suggested serials are P1-001 through P1-004.
- A reusable `Front_Arrow_Silk_4x5.kicad_mod` footprint, containing only silkscreen artwork. No decorative LEDs or decorative copper are added.
- Native KiCad SVG plots and native KiCad raytraced views. The previews show an intentionally bare mechanical template; no populated-electronics claim is implied.

## Coordinate convention and frame targets

All dimensions below are millimetres. The drawing is a **top projection**, with front/camera toward negative Y and the origin at the top-left of the board outline. Bottom-side optical reservations are projected through the board onto this same coordinate convention.

| Item | Draft geometry |
|---|---|
| Outline | 33.00 × 33.00; corner radius 2.00 |
| Mount centres | (3.75, 3.75), (29.25, 3.75), (3.75, 29.25), (29.25, 29.25) |
| Mount spacing | 25.50 in X and Y |
| Mount holes | Four Ø3.00 NPTH; grommet choice unresolved |
| Mount hardware allowance | Ø5.50; allowance only |
| PCB thickness | 1.00 target, six copper layers; illustrative stack only |
| Front arrow tip | (16.50, 1.35) on both board faces |
| Optical flow allowance | x = 5.70–17.70, y = 11.70–23.70; 12 × 12 target |
| Downward ToF allowance | x = 18.50–26.50, y = 13.70–19.70; 8 × 6 target |

The optical allowances are deliberately larger than the package bodies. They are **frame and assembly planning reservations**, not finished lens apertures, field-of-view guarantees, or KiCad DRC rule areas. They are on `User.1`, while known package-body outlines are on `User.2`. They do not create holes in the PCB. The sensors mount on the underside and look through free space below the board. Keep the battery, strap, frame webs and landing structure clear of their optical paths.

The PMW3901MB-TXQT manufacturer Rev 1.40 drawing specifies a 6 × 6 × 3.08 mm assembly with L214-ZSZ lens. Allow at least that 3.08 mm component height below the mounting surface before adding solder, tolerances and impact clearance; the final lens/PCB datum and optical-axis position must be transferred from the manufacturer drawings when placing the real footprint. The VL53L1X body is 4.9 × 2.5 × 1.56 mm. Neither body outline is a released land pattern in this mechanical template.

The 12 × 12 flow and 8 × 6 ToF reservations do not prove the full optical cone is unobstructed at operating height. Final frame CAD must check the actual optical fields, lens position, sensor-to-floor distance and attitude range. There is no battery cell or custom frame CAD in this package yet.

## Proposed pad positions

| Reference | Centre in top-view coordinates | Proposal |
|---|---|---|
| J_CAM | (9.50, 1.65) | Left-to-right: pin 1 filtered camera 5 V, pin 2 GND, pin 3 raw CVBS (`V`). Must match the final camera requirement and shared-video circuit. |
| J_TOF | (23.50, 1.65) | Optional forward head; default DNP. Pins left-to-right 1 VCC2V8, 2 GND, 3 SCL, 4 SDA, 5 GPIO1 reserve (unconnected on lean main board), 6 XSHUT. Pads are 0.70 × 1.00 at 1.00 pitch, matching the connected sensor subsection's J501 proposal. |
| J_BAT | (16.50, 30.55) | Pad 1 at x14.50 is BAT−; pad 2 at x18.50 is BAT+. A capacitor belongs across these supply nets in parallel in the eventual circuit. |
| J_M4 | (1.75, 10.80) | Front-left, three motor phase pads |
| J_M2 | (31.25, 10.80) | Front-right, three motor phase pads |
| J_M3 | (1.75, 22.20) | Rear-left, three motor phase pads |
| J_M1 | (31.25, 22.20) | Rear-right, three motor phase pads |
| J_DBG | (16.50, 25.70), underside | Six access pads as a space allowance; **no pin assignment**. Final design needs FC, AI and ESC programming access, which may require more pads or another arrangement. |

Motor names follow the default `mixerQuadX` order in official Betaflight source. `QUADX_1234` uses a different order. These labels do not assign actual MCU timer resources or establish an ESC channel mapping. The final firmware resource table and propeller-free motor check must agree with the printed labels. No rotation arrows are printed, leaving the eventual props-in/props-out setup open.

## What still prevents an AIO fabrication release

The complete electrical design must prove simultaneous fit of the flight MCU/IMU, four ESC channels, ELRS, GPS receiver and RF connection, analogue OSD, video buffer/decoder, STM32N6, external model storage, sensor supplies and all power conversion. Package-body rectangles alone are not placement proof: decoupling, crystal, escape routing, power copper, RF clearance, ground returns, thermal paths and assembly access all take area.

The illustrative six-layer stack adds to 1.00 mm including the two 0.01 mm mask layers. It is not a fabricator stackup, an impedance calculation, a via specification, or a current rating. Final outer copper thickness may need changing after ESC/voltage-drop/thermal analysis. Black/white/ENIG styling must not displace electrical or optical requirements.

The serial label and central branding are movable when component placement starts. The forward arrow, battery polarity, optical free view and frame datum must remain unambiguous after final placement. Exact sensor rotation and flight-IMU alignment are still to be tied to firmware, independently of the board arrow. An arrow does not automatically set Betaflight board or sensor alignment.

No fabrication Gerbers, drill package, assembly BOM, pick-and-place data or assembly release is included. No DRC result is used as evidence of electrical readiness. It is expected that there are zero tracks and only KiCad's unnamed net in this template.

## Files

| File | Purpose |
|---|---|
| `whoop-aio-rev-a4-mechanical.kicad_pcb` | Editable native mechanical/orientation template |
| `whoop-aio-outline-TARGET.step` | Native STEP board-body target for frame CAD; excludes all components and component clearances. User origin at board top-left (100,100 mm in KiCad); STEP's Y axis is opposite the top-view PCB convention. |
| `WhoopAIO.pretty/Front_Arrow_Silk_4x5.kicad_mod` | Reusable no-copper arrow artwork |
| `WhoopAIO.pretty/*_DRAFT.kicad_mod` | Netless solder-pad and access-pad proposals |
| `fp-lib-table` | Local footprint-library mapping |
| `geometry.json` | Machine-readable geometry, status and counts |
| `verification.json` | Measurements read back from the saved native board: arrows, mounting holes, exact front-pad dimensions/positions and zero routed electrical nets |
| `plots/front-native.svg`, `plots/back-native.svg` | Actual native top/bottom copper-and-silkscreen plots; bottom plotted mirrored for viewing from below |
| `plots/dimensioned-native.svg` | Original native plot; its board-only canvas clips external dimensions |
| `dimensioned-mechanical.svg` | Same native paths, with expanded white canvas exposing all dimensions; top projection |
| `mechanical-review.svg`, `mechanical-review.png` | Review sheet combining the true top render and dimensioned drawing |
| `renders/top-native.png`, `renders/bottom-native.png`, `renders/isometric-native.png` | Actual KiCad 3D renders of the bare mechanical template |
| `generate_mechanical.py`, `compose_review.py`, `render_native.sh` | Reproducible source and rendering commands |

## Verification actually performed

KiCad 10.0.8 parses the saved board. Its native plotter exports both copper/silkscreen sides and the dimensioned mechanical geometry. Its native raytracer renders the top, bottom and oblique views. The two arrow polygons were read back through pcbnew: both tips are at (16.50, 1.35) and both tails end at Y6.35, so both point to the same physical front edge. The underside text was visually checked for readable mirroring.

The saved template contains 14 footprints, zero tracks and one unnamed net (zero named electrical nets). This verifies the intended mechanical deliverable; it does not verify a flight controller.

## Primary references

- Betaflight official `mixer_init.c`, default `mixerQuadX` ordering, checked 4 December 2026: https://github.com/betaflight/betaflight/blob/master/src/main/flight/mixer_init.c
- Betaflight official Motors Tab, mixer and motor-direction verification: https://betaflight.com/docs/wiki/app/motors-tab
- PixArt PMW3901MB-TXQT manufacturer datasheet, Rev 1.40, 28 January 2019, mirrored by Bitcraze; package/lens drawings, figures 4–6: https://wiki.bitcraze.io/_media/projects:crazyflie2:expansionboards:pot0189-pmw3901mb-txqt-ds-r1.40-280119.pdf
- ST VL53L1X manufacturer datasheet: https://www.st.com/resource/en/datasheet/vl53l1x.pdf

The mechanical template and arrow artwork were created for this project. They do not copy Bitcraze PCB artwork or its circuit implementation.
