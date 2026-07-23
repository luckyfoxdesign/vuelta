---
type: done_short
status: done
project: app
created: 2026-07-19
---

# Version the Vuelta config schema

**Commits:**
- app `3b1926d` — "feat: version config schema"

## What Changed

- Added required top-level `schema_version: 1` to generated and example configs.
- Missing and unsupported schema versions now fail before strict field decoding, target selection, or Docker access.
- Legacy test configs receive an explicit `vuelta config init --replace --config PATH` recovery command; no migration framework was added.
- Added regression coverage for version handling and value-safe diagnostics while preserving strict current-schema decoding.
- Full tests, race tests, and lint pass in Docker.

[Full plan](../long/19-07-26-app-phase1-7-config-schema-migration.md)
