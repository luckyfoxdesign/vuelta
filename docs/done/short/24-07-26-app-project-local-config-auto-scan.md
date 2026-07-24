# Project-Local Config And Zero-Setup Scan

**Commits:**
- app `7286464` — "feat: add project-local zero-setup scan"

## What Changed

`vuelta scan` now uses or safely creates an exact-root `.vuelta.yaml`, keeps machine Docker trust and state outside project policy, and resolves `path: .` relative to the config. Gitless projects retain scan findings and candidates while reporting the structured `git_repository_not_found` capability for Git-bound snapshots and updates.

The onboarding path rejects ambiguous detection, unsafe/system roots, symlink configs and overwrite races. CLI help, README, local runbook, project map, human/JSON output, and regression coverage were updated.

[Full plan](../long/24-07-26-app-project-local-config-auto-scan.md)
