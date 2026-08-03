**Commits:**
- app `0991fe6` — "fix: enforce project machine config boundary"

---
type: task
status: todo
project: app
created: 2026-08-03
area:
  - cli
  - configuration
  - authority
related_code:
  - app/cmd/vuelta/scan_config.go
  - app/cmd/vuelta/scan.go
  - app/cmd/vuelta/project_verify.go
  - app/internal/config
  - app/internal/configinit
source:
  kind: observation
---

# Enforce the project and machine config boundary

**Status:** todo, not started
**Last checked:** 2026-08-03

## Goal

Make project-local commands use the target's `.vuelta.yaml` for workspace
policy and the default machine config only for machine authority, without
requiring `--config` or manual config changes.

## Context

During the `donutsvg` test, the natural project-local scan failed while an
explicit machine-config scan succeeded. That fallback emitted mutually
contradictory output: the result was `ready` with project verification, while
top-level warnings still called the same workspace `scan-only` based on the
machine config.

The workaround required passing a config outside the project explicitly. A
CLI-only project workflow must not depend on editing a config in the Vuelta
workspace root, copying policy into the machine config, or repeatedly adding
`--config` to ordinary target-local commands.

## Implementation Steps

1. Document and encode which fields come from project policy versus machine
   authority during local selection.
2. Prevent same-path legacy machine workspace entries from overriding or
   warning about ready project-local policy.
3. Make `scan`, `project verify`, and `update local` resolve the same combined
   configuration when invoked from the target or with `--directory`.
4. Ensure config paths and scopes in JSON describe the effective selection
   without contradictory warnings.
5. Add regression tests with a stale machine workspace and a ready project
   config for the same canonical path.

## Definition Of Done

- [ ] The normal flow works without an explicit `--config` argument.
- [ ] Project workspace policy is read only from the selected target config.
- [ ] Machine config contributes authority but is not rewritten by scans or
      verification commands.
- [ ] A ready project never also emits a machine-derived `scan-only` warning.
- [ ] CWD and `--directory PATH` select identical effective configuration.
- [ ] Docker test, race, and lint checks pass.

## Related

- Related task: `docs/backlog/todo/03-08-26-app-project-stack-drift-cli-resolution.md`
- Related task: `docs/backlog/todo/03-08-26-app-real-project-local-update-cli-only.md`

[Short summary](../short/03-08-26-app-project-machine-config-boundary.md)
