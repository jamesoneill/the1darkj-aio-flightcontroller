# What happens when the AI freezes?

A local training environment for the1DarkJ Nuron AIO Whoop. Try the receiver from the project before you have hardware. The C receiver runs in WebAssembly. Flight dynamics and the velocity controller are desktop substitutes. No hardware bridge, real motors, remote accounts or telemetry service.

## Play in five minutes

Open Nuron-Studio.html in a modern WebGL browser. The build is a portable offline installation. Copy the file into a folder you own and open it locally. To rebuild from the combined review workspace on Linux, WSL2 or Windows, run Python 3.10+ from the repository root.

```sh
python3 simulator/build.py Nuron-Studio.html
```

The browser bundle includes its dependencies. Use py -3 instead of python3 on Windows. In WSL open the containing directory via explorer.exe . and double-click the HTML file in Windows. No Windows or physical device test is claimed.

1. Confirm **C RECEIVER** in the header. If JS fallback appears, enable WebAssembly before using protocol evidence. Pick Out and back, edit speed to 250 and press **Compile & run**. This explicitly permits advisory inputs for the virtual run. Compare with 400. Save the run before restarting.
2. Press **Freeze AI**. The event log records the last accepted suggestion expiring. The exact 100 ms boundary is valid. With a 10 ms poll the first over-age decision for aligned timestamps is 110 ms. The vehicle can coast. Check the pilot feed, press A or D to take over, then pause, step and replay.
3. Try **Hold the pad** in wind. Disable texture. In **Stop before crossing** the target is a predefined mark 5.2 m forward. The stopped van obscures the approach. This tests separation in the scene without giving the policy perfect knowledge or claiming pedestrian detection. Keep clear of everyone. A contact is a failed run. Compare closest separation, control changes, acceleration and abort response in Inspect or CSV.
4. Try radio loss and brownout separately. A radio fault invokes the desktop FC failsafe. Isolated AI loss preserves pilot video. AI reset holds reset until cleared. Use Inspect to see received hex, safety mask, downsampled FPV luminance preview and synthetic power averages. Preview cost includes GPU readback, never a target inference benchmark.

Use WASD to move, QE to yaw and RF for height. Space pauses, Esc takes over. Gamepad input is opt-in under Setup. USB devices must appear to the browser as a gamepad. Check the mapping in Controls first. Reset clears faults and restarts the seed. Saving produces a maximum of 36,000 ticks. Loading a recording only consumes bounded numeric inputs. It cannot execute a policy from the file. Load a saved recording into the same build for comparison. The replay reconstructs physics and inputs, not previous window settings, editor or visual weather filters.

## Build and program

Use Linux or WSL2 with Node 24, a C11 and C++17 compiler, Python 3 and util-linux prlimit. Run from the root after reviewing source. Test browser control optionally with Python Playwright and Chromium. Run the bundled core test before SDK tests.

```sh
node simulator/core/test.cjs
sh simulator/test.sh
node simulator/sdk/headless.cjs demo.json --example "Out and back"
cc -std=c11 simulator/sdk/example.c -o /tmp/whoop-policy
node simulator/sdk/headless.cjs c.json --trusted /tmp/whoop-policy
node simulator/sdk/headless.cjs py.json --trusted python3 -I simulator/sdk/example.py
python3 simulator/studio/browser_smoke.py Nuron-Studio.html
```

Open c.json or py.json via Load. Copy example.c and whoop.h for a new project. Edit suggest, rebuild and rerun. The identical example also compiles as C++17. In Windows keep the SDK in WSL2. The browser-only editor is an expression compiler with a 2048-character input bound, no loops, external calls, arbitrary JavaScript or file access. Copy the editor text into an exercise.policy file and run with --policy exercise.policy. Parameters and units appear in Controls. Changing the source requires compiling again. The UI log and step controls expose state for debugging.

**Only run trusted native code**. The separate process has your file and network permissions. Limits contain accidental hangs, not hostile code. The Linux runner creates a fresh process group via prlimit with 128 MiB address space, 4 CPU seconds, 32 open files, 1 MiB file size, no core dump, 96 bytes per reply and a 45 ms deadline after a 400 ms first handshake. Faults terminate the process group and disable assistance. The browser stays independent. Do not execute downloaded binaries. The GUI loads the resulting input recording, it never launches native code.

## Interface and timing

The simulator samples at fixed steps independent of renderer frames. The runner sends a line every 50 simulated milliseconds on stdin with the 29 integer fields in sdk/whoop.h order. Reply with four decimal integers separated by one space and a newline, flushing stdout. All inputs correspond to the start of the step. The runner waits within its wall-clock budget while simulation time is held. Simulated transport is synchronous. The core accepts delayed timestamps explicitly for latency tests. An expired external process cannot send queued inputs.

Use forward and right velocity in mm/s, yaw in mrad/s, confidence 60–100. Each signed suggestion is within ±500. The real receiver is authoritative. See [clock, coordinate and sensor details](core/README.md) and sdk/policy.js. Timestamps are ms, odometry and horizontal GNSS are mm, battery is mV, accelerations are mm/s², gyro is mrad/s. Validity flags are 0 or 1. Use only valid samples. World coordinates, contacts and nearest bystander are debug data excluded from the policy. Day and dusk are presentation settings. Rain and wind also influence the model. The rendered AI preview samples FPV while Inspect is visible, and buffers the previous sample. It is diagnostic only. There is no image input to native policies in this protocol.

## Architecture and limits

The procedural street uses a fixed-step plant, additional side mews, residences, bus and cycle traffic. WebGL and Node share JavaScript geometry and collisions, avoiding separate scene exports or a proprietary runtime. The fixed schedule reserves crossings and gaps. Side streets use simplified static signals and a raised surface. Traffic follows authored routines without a general junction planner. Quiet mode removes moving and parked actors. Geometric occlusion is rendered. The collision volumes approximate buildings and street furniture. Scene tests sample boxes, they cannot prove continuous mesh separation. CPU and GPU load affect visible frame rate and may slow simulation time.

## Inspect the draft camera clock

Select **Board → Clock detail** or search **U304**. The default [HDI study](../hardware/rev-b0/DRAFT-hdi-escape-NOT-FOR-FABRICATION.kicad_pcb) shows 48 solid front-layer segments, five dashed In1.Cu segments and four microvia rings. PF5 (K3) and PA6 (P13) now have drawn paths. Choose **Front only · prior** to compare the [previous study](../hardware/rev-b0/DRAFT-clock-route-NOT-FOR-FABRICATION.kicad_pcb) with 43 front segments and both paths open. Switching preserves the selected net. Select a net or tap a pad or via to see its planar length, excluding via depth. Select the highlighted net again to show all five. Dots represent component centres on the full board and selected pad centres in detail. Both faces share the top-view PCB axes, independent of the proposed corner-forward frame.

Both 40 mm studies contain 162 of 533 sites. The builder checks file identities, unchanged placements, trace and via coordinates, and the two escape paths against the plans, reports and N657 pin map. The view exaggerates pad and via sizes. The supply feed remains open, and the HDI stack and reference plane are unverified. Use native KiCad for engineering review. This view does not validate clearances, return paths, timing or vehicle fit. Fabrication remains blocked.

Run `python3 -B simulator/test_clock_view.py -v` for the baseline and HDI data checks and `python3 simulator/studio/explorer_test.py Nuron-Studio.html screenshots` for the Chromium desktop and mobile-width exercise.

The original the1darkj WHOOP AIO project supplied the procedural street and programming exercises. This edition adapts that project code under the [repository MIT licence](../LICENSE), which travels inside the portable HTML. All scenery is generated locally. No external media, live camera, hardware or network account is needed.

## B0.3 engineering preview · inspect a synthetic camera

Open the offline HTML, choose **Out and back**, press **Compile & run** and open **Inspect** with the FPV view selected. Edges shows local horizontal and vertical intensity differences. Uncheck it for grayscale. **AI video** interrupts the companion stream while leaving the pilot view active. **Camera loss** removes both views. Clear faults before expecting fresh images. A frozen companion cannot publish a camera result. The offline kernel cannot supply commands to the pilot or simulator.

The same C kernel in [vision.c](../firmware/targets/n657/vision.c) runs in a second, import-free WebAssembly instance and links into the Cortex-M55 RAM diagnostic. The browser takes 88 × 54 pixels from the renderer at most once per 40 ms of simulated time and displays the previous capture. X and Y are mean absolute horizontal and vertical neighbour differences. Only the edge preview applies a 3× display gain. The preview includes desktop readback time and excludes the rendered weather overlay. The diagnostic independently uses a small 54-row region of a synthetic field. There is no claim of camera acquisition, inference, image registration or target latency.

Scene rendering skips consecutive triangle batches proven to be outside one viewing plane. Only the 3D buffer adapts resolution under load. The HUD, collisions, policy deadlines and fixed steps are unchanged. Select **Setup → Scene detail** to override. The Board tab keeps the pinned 162-site HDI study. Newer layout trials have their own native evidence outside this build.

Use the following from the repository root. Rebuilding WebAssembly needs Debian clang-19 and LLD 19.1.7. The normal page build uses the checked-in kernels.

```sh
python3 simulator/core/build_vision.py --check
node simulator/core/vision_test.cjs
node simulator/scene/clip_test.cjs
sh simulator/test.sh
python3 simulator/build.py Nuron-Studio-B03-Preview.html
CHROMIUM=/path/to/chromium python3 simulator/studio/browser_smoke.py Nuron-Studio-B03-Preview.html
```

The offline video preview supports code practice. It does not establish flight, real-time performance, physical isolation or Windows compatibility. The native SDK is for trusted local code in Linux or WSL2.
