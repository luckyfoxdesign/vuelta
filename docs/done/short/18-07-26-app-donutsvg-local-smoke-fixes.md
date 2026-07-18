---
type: done_short
status: done
project: app
created: 2026-07-18
---

# Stabilize the Local Vuelta Flow Against `dev/donutsvg`

**Commits:**
- app `6ac01aa` — "fix: make local npm dry-runs verifiable"

## What Changed

- Fixed explicit toolchain/platform onboarding and dedicated verification Compose discovery.
- Hardened local Git and Docker execution on macOS against polluted temp paths and unbounded daemon probes.
- Made npm snapshots produce exact candidates, apply the reviewed release-age policy, and retain dependencies only inside the verification sandbox.
- Verified the complete `project add -> scan -> update --dry-run -> build` flow on a clean `donutsvg` fixture.
- Passed the full Docker test, race, and lint suites.

[Full plan](../long/18-07-26-app-donutsvg-local-smoke-fixes.md)
