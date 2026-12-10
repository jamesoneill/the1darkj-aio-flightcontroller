# Rev A9 pre-fabrication audit: independent status

The user asked to complete all possible design work prior to sending a four-unit test batch for PCB manufacture and physical validation. An honest static review of the retained Rev A8 source establishes that **fabrication is not yet possible**. There is no electrically routed PCB and no complete AI/ELRS circuits. This revision implements a release-gate workflow; it does not claim completion of those missing designs.

## Actual work in this revision

- `scripts/pre_fab_gate.py`: fails closed when the *final* electrical PCB is absent (mechanical artwork alone never counts), fitted parts are unplaced, tracks/nets are absent, native KiCad unavailable/fails, complete orderable BOM is missing, target firmware artifacts/manifest are unavailable, or independent reviewer has not approved exact file hashes.
- `validation/tests/test_pre_fab_gate.py`: exercises failure modes including actual outline and export refusal. Commands and output checked in repo.
- `.github/workflows/pre-fab-hardware.yml`: PR audit plus opt-in protected-environment export job, with Native KiCad CLI installed on GitHub runner. It never authorises physical orders automatically.
- `manufacturing/handoff/component-disposition.csv`: every fitted component annotated for unresolved footprint/source review.
- `manufacturing/handoff/READ_ME_BEFORE_ORDERING.md`: exact engineering blockers, primary reference links and prototype distinction.
- `manufacturing/handoff/first-article-rfq-template.md`: fabrication/assembly inquiry, **on hold**, no cost quote or order.

## Limitations

- No `kicad-cli` was installed in the container. No native ERC/DRC performed.
- Any schematic-derived inventory is incomplete until missing RF and AI processor units are implemented; the 309 fitted references therefore *underestimate* final component count.
- No Gerbers, drills or centroid output are included; generating fake files would mislead a fabricator.
- External physical verification of 1S ESC current/thermal margin, RF noise and power brownout remains necessary after assembling the first article.

**Gate result:** `BLOCKED`; awaiting complete hardware design, native checks, firmware builds and independent pre-fab review. Normal production approval still also requires first-article electrical/flight evidence and the owner's release decision.
