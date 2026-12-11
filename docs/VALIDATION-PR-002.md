# Draft change: validation/evidence-integrity (no production release)

**Base:** `integration`
**Branch:** `agent/validation/002-evidence-manifest`
**Workstream:** independent validation (agents/05-validation.md)
**Target PR:** `integration`, draft until independently reviewed.

## Why this is necessary

Rev A8's original production gate could exit successfully if any process wrote
`production-evidence.json` containing only the expected `true` flags and a map
of arbitrary evidence links. No evidence files or hashes were checked.
This is insufficient for the first physical flight-controller prototype.

## Implemented

- Require all named technical gates to have a distinct in-repository original
  report in `manufacturing/evidence/`, an exact SHA-256 digest, offset-aware
  timestamp and named independent reviewer.
- Reject missing files, symlinks escaping the evidence directory, traversals,
  duplicate gate artifacts, hash mismatches and legacy `true`-flag manifests.
- Require owner approval metadata to identify the same GitHub repository and
  checked-out commit. Require CI context for this check.
- Keep integration pass independent of production signoff; require purchasing
  hold to stay false while prototype work remains incomplete.
- Run three synthetic/negative regression tests in GitHub Actions.

## Tested commands

```bash
python3 -m unittest discover -s validation -p test_release_gate.py -v
python3 scripts/release_gate.py --phase integration
python3 scripts/release_gate.py --phase production # expected exit 2
```

## Limitations / signoff

No physical measurements were performed and no new production evidence exists.
SHA-256 checks only detect inconsistent/corrupted files; they **cannot validate
measurement authenticity** or a reviewer identity. GitHub rulesets must enforce
final owner-only `main` approval; agents must never set release bits or place
orders themselves. Do not merge this unreviewed lane into `integration` yet.
