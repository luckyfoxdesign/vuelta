# Deterministic configuration-init wizard

**Commits:**
- app `8436ba9` — "feat: add configuration init wizard"

## What Changed

- Added `vuelta config init` with deterministic project-root detection and interactive or scriptable selection.
- Validates generated configurations before writing, protects existing files, and writes new configs as `0600`.
- Added path-confinement, detection, permissions, overwrite, and CLI tests; documented local usage.

[Full plan](../long/14-07-26-app-config-init-wizard.md)
