# Scan Pip-Tools Projects Without Pyproject Metadata

**Commits:**
- app `86ef3da` — "fix: scan pip-tools projects without pyproject"

## What Changed

- Made `pyproject.toml` optional for pip-tools source/compiled projects and
  selected the deterministic embedded Python default when runtime metadata is
  absent.
- Added structured runtime-constraint provenance and actionable typed failures
  for malformed selected metadata.
- Restricted nested `-r` and `-c` inputs to a bounded, explicit local graph
  with traversal, symlink, and secret-like path denial.
- Preserved structured per-entry diagnostics and added offline regression
  coverage for the gcpdiag, AWS CDK, and Dallinger layouts.

[Full plan](../long/27-07-26-app-scan-flexibility-04-pip-tools-without-pyproject.md)
