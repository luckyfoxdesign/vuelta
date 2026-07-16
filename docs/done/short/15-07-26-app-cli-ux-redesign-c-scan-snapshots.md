# Unified scan and format-2 snapshots

**Commits:**
- app `5bd13ee` — "feat: unify scan snapshots"

## What Changed

- Added the unified, read-only `scan` command with explicit project, directory, and all-project target selection.
- Added registered container scans and explicit adhoc local/container modes without automatic fallback.
- Introduced format-2 snapshots with origin, input hashes, policy identity, scan-time gates, release-age verification, and strict format-1 invalidation.
- Added common JSON envelopes, partial-result handling, vulnerability exit-code precedence, and copyable update follow-up commands.
- Kept legacy snapshot producers and consumers compatible during the staged CLI migration.
- Verified Docker tests, race detection, and lint checks.

[Full plan](../long/15-07-26-app-cli-ux-redesign-c-scan-snapshots.md)
