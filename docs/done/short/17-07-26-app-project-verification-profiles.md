---
type: done_short
status: done
project: app
created: 2026-07-17
---

# Add Explicit Project Verification Profiles

**Commits:**
- app `8269449` — "feat: add explicit project verification profiles"

## What Changed

- Replaced implicit single-service test selection with versioned `ready` and `scan_only` verification profiles.
- Added declarative onboarding candidates, bounded explicit-argv multi-step execution, success exit semantics, cancellation, cleanup, and fail-closed Compose validation.
- Bound snapshots to verification profile identity and exposed the plan in config validation, scan summaries, and update confirmation.
- Added regression coverage for dev/watch rejection, scan-only update blocking, profile drift, multi-step execution, timeouts, output bounds, and cleanup.

[Full plan](../long/17-07-26-app-project-verification-profiles.md)
