# Resolve Project Stack Drift Entirely Through the CLI

**Commits:**
- app `17928c2` — "fix: resolve project stack drift through cli"

## What Changed

- Changed drift detection from exact set equality to membership, so a
  persisted `node` selection remains valid when detection returns
  `docker,node`.
- Made an explicit freshly detected `--stack` repair genuine drift
  non-interactively and atomically regenerate stack-dependent project policy.
- Preserved unrelated project identity and GitHub policy while resetting
  verification to `scan_only` after a real stack change.
- Replaced manual YAML deletion/editing guidance with exact shell-safe Vuelta
  commands shared by interactive and non-interactive diagnostics.
- Added regression coverage for hybrid Node/Docker projects with
  `compose.verify.yml`, missing signals, genuine Node-to-Python drift, and
  failed atomic replacement.
- Updated the stack-resolution architecture decision and passed Docker tests,
  race detection, and golangci-lint.

[Full plan](../long/03-08-26-app-project-stack-drift-cli-resolution.md)
