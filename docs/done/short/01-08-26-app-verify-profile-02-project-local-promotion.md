# Verify profile 02 — give `.vuelta.yaml` a path from scan_only to ready

**Commits:**
- app `be191cf` — "feat: approve project verification profiles"

## What Changed

- Added `vuelta project verify approve` with project-directory and repeatable
  verification-step selection, exact plan and diff output, and mandatory
  interactive or `--yes` confirmation.
- Reused existing declarative candidate discovery and selection, then validated
  the resulting ready profile through the production Compose policy before any
  write.
- Added an atomic project-config edit that rewrites only
  `workspace.verification`, preserving every other YAML byte and the file mode.
- Added fail-closed guidance to `project verify init`, preserved scan-only
  onboarding, and covered successful promotion, existing hand-written Compose,
  rejected profiles, missing confirmation, and no-service cases.
- Updated CLI documentation and the project map; all Docker test, race, lint,
  and build checks pass.

[Full plan](../long/01-08-26-app-verify-profile-02-project-local-promotion.md)
