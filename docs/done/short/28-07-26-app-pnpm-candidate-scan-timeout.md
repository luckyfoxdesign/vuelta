---
type: done_short
status: done
project: app
created: 2026-07-28
area:
  - scanning
  - node
  - reliability
  - containers
---

# Bound And Diagnose The Gperdomor Pnpm Candidate Scan

**Commits:**
- app `13afa99` — "fix: bound pnpm candidate scanning"

## What Changed

- Identified pnpm garbage-collection pressure under the previous 1 GiB
  container limit as the cause of the apparent hang.
- Gave the reviewed pnpm candidate scanner a bounded 2 GiB memory limit while
  retaining the 1 GiB default for other managers.
- Added an owned two-minute candidate deadline with structured
  `package_scan_timeout`, partial-result preservation and exact cleanup.
- Added regression coverage for cancellation, cleanup, preserved
  vulnerability results and a subsequent successful scan.
- Confirmed both real corpus passes complete in about 30 seconds with the same
  structured result instead of an envelope-less five-minute timeout.

---
[Full plan](../long/28-07-26-app-pnpm-candidate-scan-timeout.md)
