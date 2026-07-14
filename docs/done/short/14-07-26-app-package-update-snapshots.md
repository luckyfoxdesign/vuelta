# Разделить поиск обновлений пакетов и их применение

**Commits:**
- app `9e3db1c` — "feat: add package update snapshots"

## What Changed

- Added `vuelta package scan` and snapshot-based `vuelta package update` while preserving `vuelta scan` for CVE/security checks.
- Added atomic private snapshot storage, TTL/configuration binding, input hashes, path-traversal checks, and read-only candidate scanning through the hardened egress path.
- Added tests and updated the configuration example, README, and app project map.

[Full plan](../long/14-07-26-app-package-update-snapshots.md)
