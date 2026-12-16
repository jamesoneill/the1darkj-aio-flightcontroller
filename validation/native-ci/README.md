# Native KiCad CI toolchain

The prototype audit uses the official KiCad **10.0.8** container for both jobs
in `.github/workflows/pre-fab-hardware.yml`. Ubuntu 24.04's stock KiCad 7.0.11
does not provide the native ERC/DRC commands used by `scripts/pre_fab_gate.py`.
An unpinned `apt-get install kicad` therefore produced a blocker report without
executing those checks.

## Verified source and pin

KiCad's [official Docker instructions](https://www.kicad.org/download/docker/)
identify the `kicad/kicad` image and its `ghcr.io/kicad/kicad` mirror as the
project's images for CLI automation. The
[official 10.0.8 package](https://github.com/KiCad/kicad-docker/pkgs/container/kicad/1475298620?tag=10.0.8)
retains the required release. The workflow uses the small image without the
optional 3D-model collection.

| Object | SHA-256 |
| --- | --- |
| OCI index, pinned by both jobs | `3f4a01786dfbe803a65f345c3342b765db9add913f5e9448f8356793714ddc34` |
| Linux/amd64 manifest selected by the Ubuntu runner | `05f6ac957e351bbbd9e1f9c996be997f61948ed9f94e0c3cab336bfcaf60161c` |
| Linux/amd64 image configuration | `435c07bf74fcd24dcb5ad20540c96451ae3d6f8cd1abffea796981acc9921c02` |

The public registry's index, selected manifest and configuration were retrieved
by these digests, and each raw response's SHA-256 was checked against its
identifier. The immutable configuration identifies KiCad as the vendor and
includes Python, Git, Bash, and the stock symbol/footprint libraries. It has no
custom entrypoint and defaults to the `kicad` user (UID 1000). The workflow runs
as UID/GID 0 **inside the job container** so it can write GitHub's mounted
workspace; it adds no privileged-container or device access. The version-check
step also requires the workspace to be writable.

The [official Ubuntu instructions](https://www.kicad.org/download/details/ubuntu/)
identify `ppa:kicad/kicad-10.0-releases`. Its current
[Noble amd64 package index](https://ppa.launchpadcontent.net/kicad/kicad-10.0-releases/ubuntu/dists/noble/main/binary-amd64/Packages.gz)
offers `10.0.9~ubuntu24.04.1`; the inspected package pool no longer contains
10.0.8. An exact 10.0.8 apt installation was therefore not assumed.

## Checks and limits

Both jobs use Bash with `set -euo pipefail` to require `kicad-cli version` to
equal `10.0.8`, verify `sch erc` and `pcb drc` are available, and check Python
and workspace access before running the existing commands. The audit still
preserves its JSON report and native-check artifacts on failure. The manual
export condition, protected environment, independent review requirements,
gate implementation and artifact paths are unchanged.

The local system has native KiCad 10.0.8 and can exercise the same gate, but it
has no Docker executable. Registry metadata checks and local native results
do not establish execution of the pinned container in GitHub Actions. The
first hosted run must demonstrate successful image startup, the version
assertion, and real ERC/DRC JSON reports before this CI change is accepted.

Local validation against integration `f5725c6c8fe507d7164f33790e232fd3bb61c038`
passed all 21 fabrication-interlock tests. The workflow's preflight rejected
three simulated failures: KiCad 7.0.11, a missing ERC command and a missing DRC
command. YAML comparison confirmed that both jobs retain the original events,
conditions, review environment, gate commands and artifact steps. Reproduction
commands for the existing tests and native gate are:

```sh
python3 -m unittest discover -v -s validation/tests -p 'test_pre_fab_gate.py'
python3 scripts/pre_fab_gate.py --report /tmp/nuron-pre-fab-status.json
python3 scripts/release_gate.py --phase integration
python3 scripts/release_gate.py --phase production
```

The integration gate returned 0; the production gate correctly returned 2.
The local native audit returned 0 for successful report generation with
`safe_to_export_fab_files: false`. ERC returned 5 with 16 errors, 424 warnings
and four ignored checks. DRC returned 5 with nine warnings, five ignored checks
and a schematic-parity fetch failure. All ten overall fabrication blockers
remained visible. No export command was run.

Native execution is not fabrication approval. The current audit has no
authoritative full electrical PCB and falls back to a mechanical drawing for
DRC. Those results cannot prove full-board routing, electrical DRC, footprint
correctness or hardware operation. Existing schematic findings and all other
pre-fabrication blockers remain effective. This change does not invoke the
manual fabrication job or authorize manufacturing output.
