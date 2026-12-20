# Retained-reset sequencer study — draft dependency handoff

15 December 2026 · issue 15 · **R3101 DNP; DO NOT POWER OR FABRICATE**

This optional source study is published separately from the canonical PCB and schematic. It depends on the compatible source recovered in [PR 27](https://github.com/jamesoneill/the1darkj-aio-flightcontroller/pull/27). Running `run.sh` creates a new study directory; it does not install this trial into `hardware/rev-b0`.

The recovered sequencer ancestor is `9690da9abbfbccd5a0148884de551e249a40ba05`. The independently reviewed correction is `9522021fb8f36a07cc94756513d4b66139063295`: U3114.6 now follows `HOLD_LOCAL`, so a revoked supply grant cannot immediately clear the armed-fault memory and release its own reset while HOLD remains high. LIVE qualification still prevents retained ARM from restarting the auxiliary outputs after permit recovery.

The correction adds no components and changes no candidate MPN, footprint or population state. R3101 stays DNP. The 100 additional sites already present in the inherited study are not placed on the AIO. Their values, packages and timing are not approved by this correction.

## Verification

- Fresh KiCad 10.0.8 generation/export on the composed publication branch exactly matches the independently reviewed corrected study: 2,071 native endpoints and 634 component records.
- Comparing the corrected study with its historical parent changes only U3114.6, after normalizing the descriptive net rename.
- The source checker exercises 262,144 static states plus startup, fault/recovery and shutdown sequences. The old wiring fails the sustained-fault regression.
- A separate reviewer evaluator confirmed the old self-release in all 48 fault/update-order cases and retained reset in the correction while HOLD stays high.
- Native ERC still exits 5: **16 errors, 422 warnings, four ignored checks**. This is an expected blocked engineering result, not an ERC pass.

Compact review and native-composition evidence are in [validation/power-retain-20261215](../../../validation/power-retain-20261215/). From the repository root, reproduce with a fresh directory outside the checkout:

```sh
sh integrated/revb0/sequence015/run.sh /absolute/path/to/new-study-output
```

## Unresolved electrical requirements

Independent approval covers the one-endpoint correction only. It does not approve the inherited sequencer as a whole. Early HOLD termination, minimum fault/request pulse widths, CP/RD timing, slow clock-input transitions, pin loading, CTRL depletion, MAIN/AON tracking and all filtered-domain decay remain unbounded. The separate faster-discharge study is not silently combined here. The hold-up energy deficit, UART/camera power-off isolation, qualified footprints and physical fault measurements remain open.

The digital model cannot establish analogue race immunity, supply survival or a safe power-up. Keep the fitting inhibit and all main/fabrication gates intact.
