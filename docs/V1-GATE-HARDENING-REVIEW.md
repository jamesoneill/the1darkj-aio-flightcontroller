# Rev B0 candidate gate hardening — NOT fabrication-ready

Local disposable review branch combines all four draft workstreams; remote main
and integration are unchanged. Changes are proposed for independent review only.
- Structural PCB inspection handles indentation, avoids counting nested pad nets,
  rejects duplicate reference identifiers.
- Review binds the conservative design manifest, including child sheets,
  vendored CAD, firmware artifacts, and BOM. Exact final file scope and external
  libraries still require independent review; regenerate approval after changes.
- Negative tests now use isolated fixtures rather than requiring incomplete CAD.
- Detached signed release approval avoids embedding a self-referential Git SHA.
  Positive signature verification and protected-runner provisioning remain open.
- Native report stale-file removal and missing-results checks fail closed.

Local verification: 5 fabrication tests, 3 production metadata tests, Rev A7/A8
regression and ECO 128/128 passed. Integration policy passed. Production and
fabrication gates blocked. No KiCad CLI, routed electrical PCB, approved BOM,
compiled target firmware, authenticated owner approval, or physical tests.
RF submodule is not materialized in this checkout; reference verification not rerun.
No fabrication files, hardware order, GitHub PR, remote merge, or release approval.
