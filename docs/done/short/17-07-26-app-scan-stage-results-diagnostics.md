---
type: done_short
status: done
project: app
created: 2026-07-17
---

# Report Scan Stages And Safe Actionable Diagnostics

**Commits:**
- app `73fdb9b` — "feat: report independent scan stages and safe command diagnostics"
- app `f7935a8` — "fix: recognize findings and partial scan statuses in the scheduler"

## What Changed

- Added per-target stage results (preflight, vulnerability, candidate, release_age, snapshot) with succeeded/failed/skipped/not_requested status.
- Fixed the overall-status contradiction: a `findings` state now covers vulnerabilities/candidates without a snapshot, and a `partial` state preserves an earlier stage's results instead of hiding them behind a plain `failed`.
- Extended `dockerexec`/`localexec` command errors with a safe category, exit code, and bounded redacted stderr tail (new `internal/safeerr` package), surfaced through `jsonCommandError` and human output instead of the old opaque "docker command failed".
- Fixed `vuelta-scheduler` to recognize the new `findings`/`partial` statuses so scheduled runs don't start erroring on them.

[Full plan](../long/17-07-26-app-scan-stage-results-diagnostics.md)
