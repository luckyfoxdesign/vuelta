# Review Project Stack Drift CLI Resolution

**Commits:**
- app `17d3255` — "fix: resolve hybrid project scan and update drift"

## What Changed

- Confirmed that `17928c2` correctly keeps a persisted stack valid when it
  remains among freshly detected hybrid project signals.
- Preserved the exact on-disk `Dockerfile` casing on case-insensitive
  filesystems and normalized legacy duplicate aliases in memory without
  rewriting versioned project policy.
- Deduplicated repeated identical image references in multi-stage Dockerfiles.
- Prevented Docker-only updates from resolving a nonexistent package
  toolchain while preserving snapshot-bound resolution for package projects.
- Added hybrid onboarding, verification approval, repeated scan, snapshot,
  case-sensitivity, candidate-deduplication, and Docker update regressions.
- Passed the full Docker test suite, race detector, and lint; verified the
  rebuilt CLI against `dev/donutsvg` and `dev/donotremindme/landing`.
- Split clean-sandbox verification dependency preparation into
  `docs/backlog/todo/04-08-26-app-verify-profile-05-clean-sandbox-dependencies.md`.

[Full plan](../long/04-08-26-app-review-project-stack-drift-cli-resolution.md)
