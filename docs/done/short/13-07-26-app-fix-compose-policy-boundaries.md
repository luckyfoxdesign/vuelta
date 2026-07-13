---
type: done_short
status: done
project: app
created: 2026-07-13
area:
  - security
  - sandbox
  - testing
related_code:
  - app/internal/testrunner/testrunner.go
  - app/internal/testrunner/testrunner_test.go
  - app/testdata/fixtures/
---

# Закрыть обходы Compose policy за пределы sandbox

**Commits:**
- app — no commit: `app/` is not a Git repository; deferred at the user's request. The implementation files exist on disk, uncommitted.

## What Changed

- `internal/testrunner` now accepts only a sandbox-relative regular compose file and rejects escaping paths or symlinks before Docker is invoked.
- Compose bind sources are canonicalized and must remain inside the sandbox. Named volumes must be declared locally and cannot use external names or driver options.
- Policy validation walks the target service and every `depends_on` service. It rejects privileged/host namespaces, socket and unsafe volume access, `env_file`, devices, `cap_add`, mutable images, and other external Compose sources.
- Added table-driven rejection tests, Docker-invocation markers, and reusable malicious Compose fixtures for sandbox escape, external named volumes, dangerous dependencies, devices, and capabilities.

Verified with `docker compose run --rm test`, `docker compose run --rm test go test ./internal/testrunner`, and `docker compose run --rm lint`.

---
[Full plan](../long/13-07-26-app-fix-compose-policy-boundaries.md)
