# Safe Requirements Input Graph

**Commits:**
- app `bca4ca4` — "feat: add safe requirements input graph"

## What Changed

- Expanded scan-only Python requirements input from one flat file to a bounded graph of relative requirements and constraint includes.
- Added canonical containment, traversal and symlink denial, deterministic cycle/deduplication behavior, and file/depth/record/byte limits.
- Preserved file, line, and disposition provenance while keeping unsupported or unavailable entries non-fatal to neighboring exact pins.
- Added parser, security, mixed-input, determinism, and Graphite/pydocstringformatter/anp-examples regression coverage.
- Kept `python/requirements` scan-only and rejected its candidates from update snapshots.

[Full plan](../long/27-07-26-app-scan-flexibility-06-requirements-input-graph.md)
