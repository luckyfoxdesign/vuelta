---
type: done_short
status: done
project: app
created: 2026-08-03
area:
  - automation
  - local-update
  - cli
  - real-engine-acceptance
related_code:
  - app/scripts/local-update-smoke.sh
  - app/acceptance/realengine_test.go
  - app/cmd/vuelta/project_verify.go
  - app/cmd/vuelta/update.go
  - app/internal/toolchain
  - app/internal/updater
source:
  kind: observation
---

# Harden the CLI-only local update flow

**Commits:**
- app `1f65b1e` — "fix: harden CLI-only local update flow"

## What Changed

- Added a one-command CLI-only real-engine smoke for the first-run npm update
  path through `update local --dry-run` and an explicitly selected Docker
  socket.
- Fixed trusted-endpoint use during verification setup, cross-process embedded
  toolchain snapshot restoration, platform-specific verification image digest
  selection, and protected local failure diagnostics.
- Added regression coverage proving private details are bounded/redacted and
  absent from console and public results.
- Docker test, race, lint, and Docker Desktop `linux/arm64` smoke passed.

---
[Full plan](../long/03-08-26-app-cli-local-update-smoke.md)
