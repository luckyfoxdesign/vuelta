# Store Scan Reports And Update Snapshots In The Target Project

**Commits:**
- app `db8a769` — "feat: store scan state in target project"

## What Changed

Vuelta now keeps private scan reports and authoritative update snapshots under
the exact selected project root in `.vuelta/`. Project onboarding adds the
anchored `/.vuelta/` ignore rule while leaving `.vuelta.yaml` versioned for
review.

`vuelta update` resolves the target from the current directory or
`--directory`, selects only a validated project-local snapshot, and retains
`--snapshot ID` for deterministic automation. The scheduler passes both the
target directory and exact snapshot ID.

The implementation adds hardened project-state access, bounded report and
snapshot handling, reviewed migration away from `snapshot_state_dir`, safe
cleanup, and exclusions that keep `.vuelta/` out of archives, sandboxes, and
containers.

[Full plan](../long/24-07-26-app-project-local-scan-state.md)
