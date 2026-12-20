# Issue 5 · Offline receiver and training dynamics

This step in the Rev B0 developer simulator compiles the repository's actual C receive and poll functions into an isolated WebAssembly instance per session. The remaining controller and physics run on the desktop. No Betaflight target executes here, and there is no device transport, flashing, motor output or fabrication approval. Independent review remains open.

## Run from the repository root

Use Linux, Node 22 or 24 and GCC. No package install or network is required. The generated receiver is checked in for offline use. The test checks source and binary hashes, compiles a second receiver with GCC in a temporary directory and compares decisions, replay state and all four advisory fields against both the WebAssembly receiver and the JS diagnostic implementation.

```sh
node simulator/core/test.cjs
# Reproduce the embedded binary with Debian clang and lld 19.1.7, Python 3
python3 simulator/core/build_receiver.py --check
# After reviewing source changes, omit --check to regenerate receiver.js
```

Load `core/receiver.js` before `core/flight.js` in a local HTML page. Node example from the project root follows.

```js
require('./simulator/core/receiver.js');
const {Sim} = require('./simulator/core/flight.js');
const sim = new Sim({seed:29, profile:'estimated'});
for (let i=0; i<600; ++i) {
  const a=sim.sensors();
  const vx=Math.round(Math.max(-400,Math.min(400,2*(1000-a.odom_z))));
  sim.advance({assist:true,advice:{vx,vy:0,yaw:0,confidence:95},adviceTimeMs:a.time_ms});
}
console.log(sim.engine,sim.sensors());
```

`sim.engine` is `wasm` for the compiled receiver or `javascript` for the fallback when WASM is unavailable or the script is omitted. Each WASM decision is checked against the diagnostic implementation. Disagreement latches assistance off until reset. `port.c` passes the same seven predicates to both the receive and current-advisory functions. The bundled binary has no system imports. JS fallback use must be labelled. Do not expose the simulator object, internal receiver, WASM memory, collision boxes, harness state or untrusted code evaluation to learner policies.

## Clock and input contract

`sim.advance(input={},boxes=[])` evaluates the current observation and pilot state, polls the receiver, applies the result, advances 10 ms, resolves collisions and samples sensors. It returns a mutable, reused truth state for the host renderer and test harness. Copy snapshots before retaining them. `sim.sensors()` returns an independent flat observation from the last completed step. Both use simulation time regardless of rendering speed. `sim.reset(seed)` restores the initial hover at (0, 1.85, 0) m, clears the receiver and rewindable noise stream. A companion restart leaves FC replay history intact.

* The virtual world uses right +X, up +Y and forward +Z. Orientation is Y yaw, X pitch, Z roll in radians. Positive yaw turns right. Body rates p, q, r follow X, Y, Z. `input.forward, right, up, turn` are pilot controls in [−1, 1]. Any nonzero stick revokes advice. Pilot velocity targets are scaled to 3 m/s horizontal, 1.6 m/s climb and 2 rad/s turn in this exercise.
* An explicitly enabled `assist:true` accepts `advice:{vx,vy,yaw,confidence}` integers in body forward mm/s, right mm/s, right mrad/s and percent. The receiver limits each motion component to ±500 and confidence to 60–100. The pilot alone controls `armed`, which defaults true for the airborne exercise. Advice never sets altitude, arm state or motors.
* Submit each new response once. Supply its observation's `adviceTimeMs` (integer ms) after any simulated delay. Omission means same-step delivery. Out-of-window async replies fail closed. Omit advice on silent ticks. A test harness can submit `raw` as Uint8Array instead. The wire clock wraps at 32 bits, in μs. Sequence advances modulo 65536. Only forward deltas 1–32767 pass after initialisation. Long gaps can require deliberate session reset. Protocol age 100000 μs is valid and 100001 μs is expired. With 10 ms ticks and a frame issued at zero the first expired poll is 110 ms. Revocation cannot remove momentum.
* `input.faults` accepts booleans for `freeze, replay, corrupt, restart, aiOff, brownout, range, texture, glare, video, camera, gnss, radio, battery, failsafe`. Freeze suppresses transmissions. Companion reboot, companion brownout, companion power loss or decoder outage revoke advice immediately while retaining pilot video. `camera` models failure of the single shared camera and therefore both images. `radio`, `battery` and `failsafe` take precedence over pilot and assist and command a virtual descent. This policy is a simulation assumption. `wind` is crosswind in m/s, clamped to ±10. Rain increases range and flow noise.
* `boxes` contains world-space axis-aligned solids with centre `x,y,z`, full extents `w,h,d` in metres and `type` such as `pedestrian`. `closest` is minimum surface gap to supplied solids over the run. `minPedestrian` restricts this to pedestrians. Before observation both are Infinity. Contacts count transitions into collision by object type. A moving box is sampled once per tick. There is no swept-volume guarantee, dynamic collision impulse, deformation or injury model.

## Virtual observations

| Channel | Update | Returned fields and limits |
|---|---|---|
| IMU and derived attitude | 100 Hz | gyro_x/y/z in mrad/s, accel_x/y/z specific force in mm/s², yaw/pitch/roll_mrad quantised attitude |
| Downward range | 25 Hz | range_ms, range_valid and range_mm, vertical clearance to the road or highest solid underneath. Approximate slant limit 4 m, minimum vertical clearance 40 mm, tilt cosine above 0.6 |
| Flow | 50 Hz | flow_ms, flow_valid, flow_vx/vy synthetic range-corrected velocities in mm/s. Invalid without range, texture or under glare, or at horizontal speed ≥5 m/s. odom_x/z in mm integrate valid velocity and heading only |
| GNSS | 5 Hz | gnss_ms, gnss_valid and local gnss_x/z in mm. Dropout clears the sample until refresh |
| Shared video | 25 Hz | camera_ms is delayed 40 ms, clamped to zero during startup. camera_valid and pilot_video represent path status. No pixels, AI inference or measured decoder timing in this module |
| Pilot and supply | 100 Hz | time_ms, rc link, assist eligibility before range/flow checks, battery_mv |

Invalidity injection acts immediately at the receiver even between sensor refreshes. Recovery waits for valid samples and fresh advice. Attitude, flow and GNSS are synthetic noisy observations. The estimator uses simplified direct observations in place of raw sensor drivers. No perfect world position is emitted by the estimated profile.

## Physics and calibration boundary

Four 1102 motors, 38.1 mm discs and one 1S2P Li-ion pack are owner requirements. **Every numeric model and control parameter except the specified geometry, pack topology and protocol is provisional training data.** The frozen `EST` object in flight.js contains the complete plant constants in SI. In particular the 70 g mass and two 350 mAh cell placeholders assert no real component, thrust, discharge capability, fit or endurance. Never use the simulated battery voltage as a charge, storage or safety threshold.

The plant mixes virtual torque and thrust into four lagged rotor speeds. Lift varies with squared speed, yaw torque with alternating spin. The rigid-body integration uses diagonal inertia, gyroscopic coupling, gravity, linear and quadratic relative-air drag, a spherical hull and semi-implicit Euler steps. Pitch and roll are limited to ±1.3 radians for this upright training controller. Rotor power uses ideal induced power divided by synthetic efficiency plus fixed ancillary loads. Charge integrates current over twice the illustrative cell capacity, with pack resistance half the cell value. The upper solution to V² − Vopen V + RP = 0 approximates sag. A negative discriminant clamps to half open-circuit voltage. Overload, heating, propwash, ground effect, RF propagation and pack protection are unvalidated.

* `ideal` keeps inertia and motor lag, removes random measurement noise and series resistance.
* `estimated` uses deterministic uniform noise and synthetic sag. Same seed, ordered inputs, scene and JS runtime produce reproducible hashes. Floating-point differences across engines can change exact hashes.
* `measured` is rejected. Qualification needs installed mass, inertia and centre of gravity, rotor thrust/torque/current curves across loaded voltage, motor transients, accessory rail loads, pack capacity/resistance versus temperature and state of charge, and independent sensor latency and dropout logs. Calibrate on one dataset, validate against withheld traces and record uncertainty before enabling any measured profile.

The regression reproduces the original 341-sample commanded integrals at 20 Hz, while running the plant at 100 Hz. At seed 29 the synthetic faults leave roughly −0.358 m displacement in the open-loop exercise and −0.010 m using flow feedback. A 2 m/s crosswind pad exercise then demonstrates loss of texture and manual takeover. These are reproducible software examples only. The exercise is virtual and separate from any prototype release gate.

The virtual X uses the 100 mm illustrative diagonal from mechanical/revb0, with each planar offset equal to 100/√8 mm. The graphic adds a synthetic 3 mm guard rim and the contact sphere rounds the resulting outer radius up to 73 mm. These exercise parameters supersede an earlier 32 mm offset that would overlap a coplanar 40 mm board. They define neither a frame dimension for manufacture nor a tested inertia or tolerance budget.
