---
type: done_short
status: done
project: app
created: 2026-07-16
area:
  - security
related_code:
  - app/internal/dockerexec/dockerexec.go
  - app/internal/dockerexec/endpoint_unix.go
  - app/internal/config/config.go
  - app/cmd/vuelta/docker.go
  - app/acceptance/realengine_test.go
---

# Docker Context And Daemon Identity

**Commits:**
- app `672c4a8` — "fix: bind docker commands to trusted endpoint"

## What Changed

- Added a typed, local Unix-socket Docker endpoint contract. Every caller command now receives an explicit `--host`; inherited context, host, TLS, proxy, and credential-helper configuration cannot select the daemon.
- Canonicalized and validated socket ownership and permissions, then attested daemon ID, exact server version, OS/architecture, minimum API version, and required security options before caller work.
- Added separate `docker.developer` and `production_worker.docker` configuration. The deploy worker verifies its daemon before consuming deployment work.
- Added bounded, redacted diagnostics for missing, inaccessible, or mismatched endpoints without exposing Docker configuration, environment, credentials, or socket paths.
- Added regression coverage for hostile inherited variables, exact endpoint argv, identity/capability drift, and invalid endpoints; wired the same contract into real-engine acceptance.
- Documented isolated onboarding for Linux Docker Engine and Docker Desktop macOS. Docker Desktop live real-engine smoke passed; the linked acceptance-matrix task owns the full live Linux matrix.

Verified with `docker compose run --rm test`, `docker compose run --rm race`, `docker compose run --rm lint`, `git diff --check`, and `TestRealEngineDockerEndpointIdentity` against the Docker Desktop user socket.

[Full plan](../long/16-07-26-app-docker-context-identity.md)
