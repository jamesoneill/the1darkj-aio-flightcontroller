# the1DarkJ Nuron · 18 exercises for a virtual AIO Whoop

**Simulator only.** The archive opens locally. It needs no account, hardware access or network connection. Unzip to a working folder. Open Nuron-Studio-B03-Preview.html in a desktop WebGL browser and check that the gold C RECEIVER indicator appears. If the browser shows a fallback, enable WebAssembly before comparing receiver results. Use a hardware-accelerated browser where possible.

## First run

1. Compile **Out and back**. Change speed from 400 to 250 and recompile. The target switches back after ten seconds of simulation time, so the slower run turns around earlier. Use Save before restarting.
2. Select **Freeze AI** during the outward leg. On the first poll past the 100 ms validity window the pilot gets control. A moving vehicle coasts. Press Escape to drop assist, W/A/S/D to move and Q/E to turn. Space pauses and Step advances ten virtual milliseconds.
3. Open **Inspect** in FPV. Switch Edges to see the same C intensity kernel used in the N657 RAM diagnostic. Try AI video and Camera loss in separate runs. The first affects the companion only. The second removes both feeds. Use Clear all between experiments.
4. Press **Load** and open Recordings/frozen.json. Compare radio.json, camera.json, pad.json and crossing.json. Only load exercise tapes. report.json contains results, not inputs. The crossing policy stops at a fixed mark. There is no pedestrian detector.

## Programme a policy

Run the following inside the extracted developer kit. Use Node 24, Python 3.12, GCC, G++ and util-linux under Linux or WSL2. The embedded WebAssembly kernels work offline. The browser and Node use the same fixed-step model. Edit simulator/sdk/exercise.policy, rerun the first command and load my-run.json into Studio. Choose an unused output filename.

```sh
node simulator/sdk/headless.cjs my-run.json --policy simulator/sdk/exercise.policy
node simulator/sdk/workshop.cjs my-recordings
sh simulator/test.sh
cc -std=c11 simulator/sdk/example.c -o /tmp/nuron-example
node simulator/sdk/headless.cjs c-run.json --trusted /tmp/nuron-example
node simulator/sdk/headless.cjs py-run.json --trusted python3 -I simulator/sdk/example.py
```

Only run native examples you have inspected and trust. They have time and resource limits, with no security sandbox. The C and C++ interface uses 29 virtual sensor fields from whoop.h. Return forward and right speeds in mm/s, yaw in mrad/s and integer confidence. The interpreter accepts only bounded expressions. It has no motor, altitude or arming interface. The firmware commands and full HTML builder described in the source guides need the separate engineering checkout.

## Interpret the recordings

Each tape covers 22 simulated seconds at 100 Hz. Advice is sampled at 20 Hz. The fault cases begin at tick 400. Frozen advice expires at tick 406 because the previous accepted packet arrived at 395. The receiver accepts exactly 100 ms. Pilot control returns at the first over-age poll, 110 ms. Physical stopping is not implied. When texture returns at tick 500, a valid sampled observation and a fresh 20 Hz message are required, so assistance resumes at 505. Range and glare similarly resume at 495. Radio and battery failures invoke the simulated FC failsafe. Compare the event arrays and state hashes in Recordings/report.json. Hash equality applies to the tested engines and versions.

The simulation uses a synthetic 1S2P pack, 1102 motors and 38.1 mm props. The controller, sensor error, energy and physics profiles have no hardware calibration. No live device connection, ESC installation, physical validation or release is included.

## Verify replay

On Linux with Python Playwright and a local Chromium binary, run the commands below. The browser test disables network access. It verifies the recorded input digest, runs the Studio playback loop, and checks that the WebAssembly receiver is active. Node must reproduce every recorded state digest. On cross-engine hash differences it checks exact source, reason, contact count and pilot video on every tick and bounds the absolute difference in each position, attitude angle and voltage to 1e-10 in model units. A changed takeover tick fails even if the trajectory is identical. This threshold covers floating-point rounding only.

```sh
node simulator/core/test.cjs
CHROMIUM=/path/to/chromium python3 -B simulator/sdk/replay_test.py Nuron-Studio-B03-Preview.html my-recordings
```

The Board tab shows the earlier 162-site study. The new 181-site return-path experiment is a separate KiCad draft in the companion engineering package.
