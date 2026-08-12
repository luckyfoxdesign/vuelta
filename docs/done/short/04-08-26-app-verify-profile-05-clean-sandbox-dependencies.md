# Make Clean-Sandbox Verification Dependencies Runnable

**Commits:**
- app `c5bb5c7` — "feat: prepare clean verification dependencies"

## What Changed

- Added a snapshot-bound dependency-preparation stage before offline
  verification for clean tracked-files-only sandboxes.
- Installed exact npm or pnpm lockfile dependencies through the managed
  egress boundary without copying host package state or credentials.
- Kept lifecycle scripts disabled and rejected workspaces, local-path
  dependencies, unapproved project package-manager configuration, and changed
  preparation inputs.
- Included preparation policy, manifests, lockfiles, platform, and toolchain
  identity in stale-snapshot validation for package and hybrid Docker updates.
- Added distinct bounded CLI outcomes for preparation failure, verification
  timeout, and test failure, plus regression fixtures and cleanup coverage.
- Passed Docker tests, race tests, lint, build, and a real clean-project CLI
  scan plus dry-run update without changing the checkout.

[Full plan](../long/04-08-26-app-verify-profile-05-clean-sandbox-dependencies.md)
