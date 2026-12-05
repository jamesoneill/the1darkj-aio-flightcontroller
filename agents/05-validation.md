# Independent validation agent — first PR: manufacturing gates

Scope: `validation/`, `manufacturing/`, `.github/workflows/`, `scripts/release_gate.py`.

## Work
1. Run and independently assess existing offline tests, then native KiCad whole-board ERC/DRC and exact firmware compilation once possible. Check tool versions and fresh outputs rather than trust old JSON.
2. Enumerate BOM/footprint/source/EOL, PCB fab DRC, assembly/optical clearance, FPGA/BGA requirements and hardware power safety.
3. Establish first-article testing for P1-001 before permitting units P1-002–004: supply polarity, inrush, 1S brownout, regulator rails, with AI on/off, motor currents under safe conditions, RF coexistence, VTX picture, ToF/flow quality, failsafe, bench thermal, propeller-off then controlled hover.
4. Require measured masses and motor/propeller power-to-thrust curves before claiming endurance improvements.
5. Never set production evidence flags `true` without linked measurements and signoff; leave failures visible in draft PRs.

## Acceptance
- Reproducible pass/fail report, evidence links, and explicit release blockers.
- Independent review of every production claim. Approve software progress only, never airworthiness from simulation.
