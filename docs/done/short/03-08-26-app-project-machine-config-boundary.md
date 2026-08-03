# Enforce the Project and Machine Config Boundary

**Commits:**
- app `0991fe6` — "fix: enforce project machine config boundary"

## What Changed

- Made project-local `scan`, `project verify init`, and `update local` resolve
  workspace policy from the exact target's `.vuelta.yaml`.
- Limited matching legacy machine workspace entries to the machine-owned
  `toolchain_profile`; stale names, stack settings, verification state, and
  warnings no longer enter effective project policy.
- Removed the legacy machine Git allowlist fallback from project-local policy
  while preserving machine-owned Docker, state, security, update, push-mode,
  and toolchain authority.
- Prevented scan, verification, and local update resolution from implicitly
  migrating or rewriting machine configuration.
- Added regression coverage for stale scan-only machine entries, ready project
  policy, CWD versus `--directory`, config immutability, and verification
  initialization without an explicit `--config`.
- Documented the authority boundary and passed Docker tests, race detection,
  and golangci-lint.

[Full plan](../long/03-08-26-app-project-machine-config-boundary.md)
