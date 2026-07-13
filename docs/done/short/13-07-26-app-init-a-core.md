---
type: done_short
status: done
project: app
created: 2026-07-13
area:
  - core
  - architecture
related_code:
  - app/go.mod
  - app/cmd/vuelta/main.go
  - app/internal/config/config.go
  - app/config.example.yaml
  - app/compose.yml
---

# vuelta — часть A: стек, архитектура, конфигурация

**Commits:**
- app — no commit yet: `app/` was scaffolded without `git init` at the user's request (they will initialize and link the repo later).

## What Changed

- Scaffolded `app/` from `_templates/sub-repo/.` (no `git init` — deferred to the user) and filled `CLAUDE.md`/`AGENTS.md`/`PROJECT_MAP.md` placeholders.
- Created the Go module (`github.com/luckyfoxdesign/vuelta`, go 1.26) and the directory skeleton from §4: `cmd/vuelta/` plus one `internal/*` package per pipeline stage (config, scanner, updater, vulnscan, githubalerts, sandbox, testrunner, autofix, gitops, tasks, notify) — all stubs except `config`.
- Implemented `internal/config`: structs mirroring the §5 config.yaml schema, strict YAML decoding (`KnownFields(true)`), and `Validate()` covering workspace path/git existence, `stack`/`package_manager` pairing, image refs pinned to a real `sha256` digest (not just the `@sha256:` substring), a required `git.allowed_changed_paths` allowlist, and `docker_images.files` staying inside the project as non-symlink regular files. `PermissionWarning()` flags a config file that isn't `0600`.
- Added `cmd/vuelta config validate <path>`, exercised against `config.example.yaml` inside Docker — correctly rejects the example's placeholder paths and digests.
- Added Docker-only tooling: `Dockerfile` + `compose.yml` (`test`, `lint`, `tidy`, `build`), pinned `golangci-lint` to `v2.12.2-alpine`. `go mod tidy`, `go test ./...`, and lint all run clean via `docker compose run --rm <service>`.
- Wrote `config.example.yaml` (§5) and `README.md` (stack/architecture summary).
- Implemented `scripts/update-project-map.sh` (was a TODO stub) — regenerates the `PROJECT_MAP.md` generated block from package doc-comments and repo structure.

Out of scope (later parts B–I): actual scanner/updater/vulnscan/sandbox/autofix/gitops/tasks/notify logic.

---
[Full plan](../long/13-07-26-app-init-a-core.md)
