# Agent workstreams — baseline / completion definition

**Starting point:** Rev A8 archive dated 2026-12-05. No production PCB or four built units.

Each lane must create an issue, work on its own branch from `integration`, and submit a PR. The integrator acts only after relevant PRs are reviewable.

| Lane | First issue | PR output | Current state |
|---|---|---|---|
| 1. Power & AI | STM32N6 sequenced supply, model-memory pinout and shared CVBS camera decoder isolation | ERC-clean AI schematic + power software and measured/modelled budget | NOT STARTED |
| 2. RF & GPS | Build supported UART ELRS receiver circuit and finish GPS RF/antenna coexistence | Matched RF circuit + tested firmware target + keepouts | NOT STARTED |
| 3. Flight & sensing | Real Betaflight board target, gyro/ESC/DShot and optical flow + ToF integration | Native firmware build and safety tests | NOT STARTED |
| 4. ESC & PCB | Qualified 1S ESC drive; finish footprint selection and complete routing | Routed full KiCad PCB, ERC/DRC, manufacturing candidate outputs | NOT STARTED |
| 5. Validation | Independent CI, BOM review, test/acceptance framework | Test evidence and release gate; 4-unit prototype plan | NOT STARTED |
| 6. PR integrator | Independent review and integration of the above | Feature merges to integration, draft main PR and report, owner approval required | WAITING |

**Definition of done for code PR:** CI green, independent review, unambiguous hardware source references, no hidden blockers, tests and risks documented.

**Definition of done for production:** fully routed PCB, no meaningful ERC/DRC faults, complete sourced BOM, real compiled Betaflight/ELRS/Bluejay/AI binaries, one prototype electrically tested and flown within safety limits, and owner-reviewed acceptance evidence before release of the other three units.

The integration PR does not grant production approval.
