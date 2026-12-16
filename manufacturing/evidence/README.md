# Original manufacturing evidence (release remains BLOCKED)

**No hardware evidence has been collected or supplied.** This directory is a
placeholder for reports produced by qualified human-controlled measurement and
manufacturing tools. Never create fake test files to make CI green.

Pull requests and branch pushes to `integration` and `main` run the engineering
checks, including the integration hold and negative tests for missing or invalid
evidence. They require no physical measurements to merge source.

[Production readiness](../../.github/workflows/production-readiness.yml) checks
the selected revision on manual dispatch and on tag creation or update. Run
`python3 scripts/release_gate.py --phase production` to check it locally.
The job reports readiness only. It cannot publish a release, approve an order
or export fabrication files. The pre-fabrication review remains separate.

The release manifest is `manufacturing/production-evidence.json`, intentionally
**absent** from this unfinished AIO repository. The fail-closed production gate
requires schema version `1` and the first prototype serial `P1-001`.

Each technical gate in `scripts/release_gate.py::REQUIRED_EVIDENCE` requires:

```json
{
  "passed": true,
  "artifact": "manufacturing/evidence/unique-real-report.pdf",
  "sha256": "<64 hexadecimal characters of the original evidence file>",
  "reviewer": "<independent engineer or lab identifier>",
  "tested_at_utc": "<offset-aware timestamp e.g. 2027-03-02T10:21:00Z>"
}
```

The owner approval entry requires an approval PR URL and exact commit SHA:

```json
{
  "owner_approval": {
    "approved": true,
    "pull_request_url": "https://github.com/OWNER/REPO/pull/NUMBER",
    "commit_sha": "<the precise Git commit being approved>"
  }
}
```

All values above are **schema examples, not actual evidence**. The release
script checks that files exist within this evidence directory, validates their
hashes, detects reuse of one report for different gates, and checks approval
metadata against the GitHub CI commit. Hashes do not prove a report is genuine;
manual inspection, first-article flight testing, and GitHub owner-only merge
rules are still mandatory.

The actual release process needs verified native KiCad whole-board ERC/DRC,
RF/supply/video/motor bench checks, firmware compiled for the finished target,
first-article approval, and final owner authorization. Passing this script
should only mean the submitted evidence is *structurally consistent*.

## Detached owner approval (candidate gate hardening)

The historical embedded `owner_approval` example above is no longer accepted.
After the exact candidate commit and evidence manifest are finalized, the owner
must sign a separate JSON document containing `approved: true`, `commit_sha`,
`pull_request_url`, and `evidence_manifest_sha256`. The trusted release runner
must provision `AIO_OWNER_APPROVAL_FILE`, `AIO_OWNER_APPROVAL_SIGNATURE`,
`AIO_OWNER_KEYRING` and `AIO_OWNER_FINGERPRINT` outside the untrusted checkout.
The detached signature is verified with gpgv. Do not provision these settings
from PR-controlled files or allow a PR to alter the trusted release verifier.
The existing GitHub workflow has not been provisioned with this trust root and
therefore must continue to fail closed. Independent review is required before
adopting this candidate implementation. No signature or approval has been issued.
