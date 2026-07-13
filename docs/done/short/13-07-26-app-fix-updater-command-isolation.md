---
type: done_short
status: done
project: app
created: 2026-07-13
area:
  - security
  - updater
  - sandbox
related_code:
  - app/internal/updater/updater.go
  - app/internal/updater/updater_stacks.go
---

# Устранить shell injection и усилить контейнер updater

**Commits:**
- app — no commit: `app/` is not a Git repository; folder-only changes explicitly authorized by the user.

## What Changed

- Replaced the NPM shell command with separate `npx npm-check-updates@<version> -u` and `npm install` argv invocations.
- Strictly validate `npm_check_updates` as an exact `MAJOR.MINOR.PATCH` version before either command runs.
- Added Bun support with an immutable image reference, separate `bunx`/`bun install` argv, and `bun.lock` allowlisting.
- Centralized the updater container baseline: non-root user, no-new-privileges, dropped capabilities, CPU/RAM/PIDs limits, isolated temporary home, and no inherited host environment or Docker socket.
- The default runner fails closed until the sandbox provides a registry-scoped egress policy; it never uses Docker's unrestricted default network.
- Added regression tests for argv, invalid NCU input, Bun, fail-closed egress, and required Docker flags. Verified with Docker test and lint services.

[Full plan](../long/13-07-26-app-fix-updater-command-isolation.md)
