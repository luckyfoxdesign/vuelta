---
type: done_short
status: done
project: app
created: 2026-07-28
area:
  - scanning
  - cli
  - reliability
  - containers
---

# Add A Configurable Project Scan Timeout

**Commits:**
- app `849513d` — "feat: add configurable project scan timeout"

## What Changed

- Added `vuelta scan --timeout DURATION` with a four-minute default and a
  one-hour maximum.
- Applied an independent deadline to every project under `scan --all` and
  continued after project timeouts while preserving invocation cancellation.
- Added stable `scan_timeout` output with the active stage, effective duration,
  completed stages and explicit unstarted stages.
- Prevented timed-out scans from publishing ready snapshots while preserving
  existing state and bounded cleanup behavior.
- Updated help, README and corpus classification; full test, race and lint
  suites pass.

---
[Full plan](../long/28-07-26-app-configurable-project-scan-timeout.md)
