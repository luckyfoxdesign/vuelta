---
type: done_short
status: done
project: app
created: 2026-07-16
area:
  - security
related_code:
  - app/internal/localexec/localexec.go
  - app/internal/localupdate/localupdate.go
  - app/cmd/vuelta/scan.go
---

# Harden Local Tool Resolution

**Commits:**
- app `3c83346` — "fix: harden local tool execution"

## What Changed

- Added a shared `internal/localexec` boundary with a compiled-in package-manager/scanner allowlist and canonical absolute executable resolution.
- Local tools are rejected when they resolve inside the target project, are not regular executables, or are group/world-writable.
- Every invocation receives a fresh private `0700` HOME/cache/config/temp tree and a minimal environment that does not inherit caller PATH, credentials, proxies, or tool-specific configuration.
- Package-manager diagnostics and scanner JSON now use shared bounded-output and cancellation policies; scanner stdout remains separate from its bounded stderr tail.
- Added regression coverage for hostile executable provenance, environment isolation, permissions, cleanup lifecycle, output limits, cancellation, and explicit local-mode routing.

Verified with `docker compose run --rm test`, `docker compose run --rm race`, `docker compose run --rm lint`, and `git diff --check`.

[Full plan](../long/16-07-26-app-harden-local-tool-resolution.md)
