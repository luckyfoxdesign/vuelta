# Filter No-Op Package Update Candidates

**Commits:**
- app `48f5f9d` — "fix: filter no-op package candidates"

## What Changed

- Added shared candidate-version normalization and equality detection.
- Removed equal current/target pairs at the package decoder boundary.
- Added fail-closed policy, snapshot, and mutation guards against no-op
  candidates.
- Made no-op-only scans stay `clean` without publishing an update snapshot or
  changing package files.
- Added npm, semantic-version normalization, mixed-result, snapshot, policy,
  and updater regression coverage.
- Docker test, race, and lint all passed.

[Full plan](../long/03-08-26-app-filter-noop-package-candidates.md)
