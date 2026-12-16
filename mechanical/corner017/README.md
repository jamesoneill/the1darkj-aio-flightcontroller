# the1DarkJ Nuron • H1-forward frame study

Issue 17 • Rev B0 • 15 December 2026 • Geometry study only. Do not print, assemble or fly.

The Python generator reads eight real Edge.Cuts segments, four 3 mm mounting targets at 25.5 mm pitch, both underside sensor courtyards, all 12 motor pads and the FRONT text. It rotates the KiCad top view clockwise by 45° to put H1 at the nose. The revised 40 mm return study (SHA-256 5e407b676b13ed2c2079c311e97a550b450c2a0ccbde98acf18e273ae3b90575) now has two arrows aligned to H1. The original 40 mm HDI study still points 45° right of the new nose. The 48 mm comparison has a front-side three-stroke arrow aligned to H1.

The first frame study used the FRONT label location as a proxy for direction. This gave the wrong result for offset lettering, so this version checks the direction of the actual artwork. Each seven-point polygon must have a symmetric head and parallel stem. Its vector runs from the midpoint of the tail to the apex. The 48 mm strokes require a common tip and a shaft bisecting the other two strokes. The signed angle relative to H1 uses the top-view board coordinates on both faces. Positive is clockwise. The text only establishes that the label exists. This does not check silkscreen legibility, copper interference or the IMU transform. Review both silk arrows, camera placement, motor routing, IMU, optical flow and flight-controller alignment together. Never infer a firmware setting from the diagram alone.

## Reproduce

Run from the repository root with Python 3.12. CadQuery 2.7.0 is required for the in-memory solid checks. The optional second board comes from the separate PR 25 return study, SHA-256 d7b883290fa72570151ea8926727bf27124c052faace38f851977ff5364ec0b1. That input and the 40 mm board are independent alternatives. Set RETURNS to the folder holding the 40 mm return study PCB. Omit both input arguments for the original single-board HDI study. The optional browser test expects the new 40 mm and the separate 48 mm return studies, Playwright and Chromium.

```sh
d=mechanical/corner017
python3 -B "$d/test_frame.py" -v
out=$(mktemp -d)
python3 -B "$d/frame.py" --board "$RETURNS/DRAFT-returns-NOT-FOR-FABRICATION.kicad_pcb" --cad --out "$out" --other "$STUDY/hardware/rev-b0/TOOTHPICK-48-STUDY.kicad_pcb"
CHROMIUM=/path/to/chromium python3 -B "$d/test_view.py" "$out"
```

Open Nuron-Frame-Study.html offline. Compare the 40 mm and 48 mm boards at 88 mm motor diagonal. At 1.25 mm trial tip gap and 1 mm guard wall, the projected guard clears the smaller outline by 2.70 mm and overlaps the larger by 1.30 mm. Bare prop diameter is fixed at 38.1 mm. Positive static gaps exclude mounting, wiring, tip run-out, flex and tolerances. The viewer recalculates horizontal projections, not the CAD solid. Use --base, --gap and --wall for further CAD trials with positive clearances.

## Results

The Studio training model uses a 100 mm diagonal. For each motor the nearest nominal board edge is halfway between the diagonal and the board side length in the radial coordinate. Subtract 19.05 mm for disc clearance or 21.30 mm for outer guard clearance.

| Quantity | 40 mm HDI | 48 mm return |
|---|---:|---:|
| Disc to outline | 10.95 mm | 6.95 mm |
| Guard to outline | 8.70 mm | 4.70 mm |
| Diagonal at projected guard tangency | 82.60 mm | 90.60 mm |
| Adjacent guard gap | 28.11 mm | 28.11 mm |

The candidate frame is a single connected CadQuery solid with eight 1.7 mm wide beams tied to an annulus, four trial 5 mm high bosses with 3 mm bores, 15 mm diameter uncut motor pads, three spokes under each guard and four annular guards. Base geometry is 1.8 mm thick. Swept cylinders span z = 8–11 mm for this experiment only. CadQuery found zero common volume with these four sweeps and the central 15.18 mm radius vertical aperture. The corrected courtyard envelopes leave conservative radial margins of 6.06 and 2.04 mm beyond U503 and U504 respectively for the locked 40 mm return study. This does not model lens stacks, field cones or the battery. Keep that central path open beneath the PCB. Actual pack dimensions, connector bend, straps and mass are unknown. The matching professional 1S2P pack needs a separate retention and clearance design.

[BETAFPV 1102 Specifications](https://betafpv.com/collections/2024-prime-day/products/1102-13500kv-brushless-motors) list three M1.4 mounting points on a 6.6 mm circle. The viewer assumes equally spaced centres with provisional clocking. No tapping, screw depth or clearance fit is specified. With the existing motor numbering the projections from M2 and M3 phase pads to motor axes span 45.50–51.09 mm. A 37 mm harness would require cable-exit and slack verification. Consider moving the relevant pads before final routing. The listed thrust data uses a different propeller. It does not qualify this combination.

All frame section dimensions are design variables. The 4.5945 cm³ CAD volume includes uncut motor pads and excludes canopy, fasteners and pack retention. Multiply final sliced material volume by measured printed material density to budget mass. Printed short-fibre composite requires coupon, layer adhesion, flex, impact, vibration, RF and insulation tests. Validate mounting hardware, sensor sight lines, component heights and all-up propulsion before selecting an envelope. Neither case demonstrates whole-aircraft fit, weight, thrust margin or endurance. No production or purchasing authority.

## Optical courtyard envelope correction

The recovered `e0f8653` extractor used the optical courtyard vertices without their declared stroke width. Independent regeneration on 15 December reproduced its one valid 4,594.4963 mm³ frame solid, but the reported optical margins were larger than those from KiCad 10.0.8's native courtyard bounding boxes.

The extractor now reserves the **full declared stroke width** around each rectangle/line endpoint before building a conservative, centred local rectangle and applying the H1 transform. Full-width expansion is a deliberate bounding choice, not an added hardware tolerance or a claimed physical sensor size. Both current optical courtyards declare 0.05 mm strokes. For the exact locked board, native containment checks confirm this envelope encloses the native courtyard polygons and their complete bounding boxes. [KiCad's courtyard cache implementation](https://docs.kicad.org/doxygen/footprint_8cpp_source.html) processes closed shapes and line widths; simply reading vertex coordinates does not reproduce its bounding geometry.

| Radial margin at the 100 mm trial diagonal | Recovered raw-vertex report | Native KiCad bounding box | Corrected reserved envelope |
|---|---:|---:|---:|
| U503 | 6.12777 mm | 6.06958 mm | 6.06311 mm |
| U504 | 2.09956 mm | 2.04619 mm | 2.04026 mm |

The correction changes the optical keepout rectangles used by the clearance calculation and viewer. The frame solid, PCB, mounting pattern, parts, motor numbering and all release/fit holds remain unchanged. The near-aperture regression demonstrates why this matters: a hypothetical shifted ToF courtyard fits by raw vertices but fails once its declared stroke is reserved. That mutation exists only in the test fixture.

This proof applies to PCB SHA-256 `5e407b676b13ed2c2079c311e97a550b450c2a0ccbde98acf18e273ae3b90575` and native KiCad **10.0.8**. It is not a general-purpose footprint interpreter. Missing/nonpositive strokes and unsupported optical courtyard curves/polygons are rejected. The pre-existing restriction to B-side optical footprints at 0°/180° remains. Changed footprints, placements, transformations, board revisions or KiCad versions require another native review.

For this single-board proof, run the generator without `--other`, then use KiCad's Python environment (separate from the CadQuery environment if needed):

```sh
python3 -B mechanical/corner017/frame.py --board "$RETURNS/DRAFT-returns-NOT-FOR-FABRICATION.kicad_pcb" --cad --out "$out/revised"
/usr/bin/python3 -B mechanical/corner017/check_native_optics.py "$RETURNS/DRAFT-returns-NOT-FOR-FABRICATION.kicad_pcb" "$out/revised/geometry.json"
```

Native proof, CAD regeneration and the old-envelope rejection are recorded in `native-optics.log`. Optical field cones, lens stacks, wiring, actual motor and matched 1S2P pack geometry, fasteners, printed strength and complete assembly fit remain unqualified. The 48 mm historical comparison is not covered by this locked-board native proof.

## Publication boundary

This optional draft restores the seven-file frame module from `59137e9`, `e0f8653` and the independently reviewed correction `142872e`. The public HDI input and `integrated/sexpr_audit.py` are already present in the recovered source merged by [PR 27](https://github.com/jamesoneill/the1darkj-aio-flightcontroller/pull/27). The nine default geometry tests and default `frame.py --cad` run use that public input; no private 48 mm board is copied or required.

The exact-board native optical proof requires the separately retained 40 mm return-study input, supplied explicitly with `--board`. Its missing input is a blocked optional verification, not a passing default check. No later sequencer, discharge or assembly branch is imported here. The canonical PCB and schematic remain unchanged.

The default nine geometry tests now run in engineering CI. Independent review and publication rerun logs are retained in [validation/frame-optics-20261215](../../validation/frame-optics-20261215/). This is geometry-source review only; the physical fit and release holds above remain active.

## Whole-aircraft audit for issue 17

Run `python3 -B mechanical/corner017/airframe.py` from the repository root. Keep the printed board and input digests with the CI revision. The public HDI study's two arrows agree with one another but point **45° clockwise from H1**. This is an unresolved orientation conflict for a corner-forward layout. Do not apply a flight-controller transform or change the board from this projection alone. The parser now rejects a mixed curved courtyard and duplicate mechanical references.

The [BETAFPV motor specifications](https://betafpv.com/products/1102-13500kv-brushless-motors) give candidate four-motor subtotals of 11.80 g at 18000 KV or 11.16 g at 22000 KV. A 6.6 mm bolt circle and nominal M1.4 shank leave 3.50 mm radially inside the assumed 15 mm land. This is neither a drill size nor a fit determination. Confirm the exact variant, bell/lead exit and cable mass, screw head, engagement, installed heights and clocking. Test the 1.5 mm shaft against a documented 38.1 mm propeller hub. Manufacturer LiPo and different-prop data do not establish 1S2P Li-ion performance. Compare all 12 axis-to-pad distances against real harness routing including slack.

Copy `airframe-inputs.json` to a separate working file and supply `--inputs FILE`. Unknown entries are null. Entries need a source reference and mutually exclusive accounting:

- Each mass value is a group total `{"g": number, "source": string}`. Include the complete populated board once, exclude integrated items from all external groups and count leads only once. Use a consistent mass basis for every group. The motor comparison is never inserted automatically.
- Supply a complete mission as a list of contiguous phases with `seconds`, `mean_battery_w` and `source`. Integrate the mean of simultaneous voltage × current measured or modelled at the pack terminals over each interval. That already includes conversion losses, propulsion, camera, VTX and AI. Do not add rail loads again. This calculates energy drawn by that profile, not battery capacity or endurance. The historical A8 scenarios do not constitute B0.3 measurements.
- For the matched 1S2P pack supply `x, y, width, depth, height, reserve, source`. Coordinates in mm refer to the centre of an axis-aligned bounding box in the rotated frame, +x right and +y aft. Include retention, lead bend and connector in the envelope. Reserve is an additional isotropic spacing. The check reports planar distances to prop discs, guard envelopes, posts and the full central downward opening. A negative gap requires review of the vertical stack. Height is collected but the z model, wires, beams and component clearances remain open.
- For each downward device supply `half_angle_deg, distance_to_exit, offset_and_tolerance, source`. Use a cone containing the full worst-case optical field, including tilt, lens offset and package tolerances. Distances are mm. The projection subtracts lateral spread and offset from the reserved courtyard margin to the trial frame aperture. A positive margin is insufficient to prove visibility beyond that plane.

All results are design screens. No mass, endurance, pack fit, optical performance, structural qualification, purchasing or release is claimed. No fabrication outputs.
