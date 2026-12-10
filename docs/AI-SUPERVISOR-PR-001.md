# Draft feature: AI power supervisor, engineering lane 1

**Work branch:** `agent/power-ai/ai-supervisor` based on `integration`. **GitHub PR:** not created; no accessible dedicated repository.

**Intent:** Add a host-testable, fail-closed request gate ahead of the dedicated STM32N657 power sequencer and analogue-video decoder capture. The module does not manage Betaflight, ELRS, main camera/VTX, motors or flight supplies.

## Conditions

- Mission requested, RC receiver healthy, battery acceptable and no overcurrent -> request AI power sequencer startup.
- Require rails power-good, processor boot-ready and fresh independent heartbeat continuously for 50 ms after startup before video decode may begin.
- Timeout startup after 2 s; lose any critical condition -> latch AI fault and revoke sequencer/capture requests.
- Require mission request deassertion and healthy power/current before clearing a latched fault.
- All time calculations use uint32 modulo arithmetic, with a documented requirement to sample more frequently than a counter half-wrap.

## Local tests

`python3 validation/run_a8.py` — PASS, including the new supervisor host compile and dynamic test cases for startup, ready-stability, rail glitch, heartbeat failure, brownout/overcurrent, startup timeout and wraparound.

`python3 scripts/release_gate.py --phase integration` — PASS.

`python3 scripts/release_gate.py --phase production` — intentionally BLOCKED, as the power sequencer, layout and hardware tests do not yet exist.

## Known limitations / review request

1. This is **not** an STM32N6 power sequencer driver and has no GPIO/PWRGOOD wiring. It must be integrated with the real, manufacturer-reviewed power circuit before flight.
2. Caller must verify heartbeat freshness from timestamps and must not use a stale `true` flag indefinitely.
3. `eco_power_decide` currently exposes a baseline desired AI state. The target integration must combine both policies as logical AND: capture only when eco policy *and* the supervisor permit it. No code path may bypass the supervisor.
4. This code was tested with the host compiler, not the embedded target toolchain or actual brownout/oscilloscope measurements.
5. Independent engineer review required before merging into integration.
