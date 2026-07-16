**Commits:**
- app `954d8ec` — "fix: harden git process boundary"

---
type: task
status: done
project: app
created: 2026-07-16
area:
  - security
related_code:
  - app/internal/gitexec
  - app/internal/scanner/scanner.go
  - app/internal/gitops/gitops.go
  - app/internal/sandbox/sandbox.go
  - app/internal/tasks/tasks.go
  - app/internal/deployworker/tag.go
  - app/internal/githubalerts/githubalerts.go
  - app/internal/vulnscan/vulnscan.go
  - app/internal/configinit/init.go
  - app/cmd/vuelta
related_docs:
  - docs/wip/SECURITY_AUDIT_FABLE5.md
source:
  kind: observation
---

# Harden Git Process Boundary

**Status:** done
**Last checked:** 2026-07-16
**Finding:** F5-CRIT-001

## Goal

Исключить выполнение repo-controlled Git hooks/helpers и подмену Git binary/environment во всех scan, update, task и deploy flows.

## Context

Git запускался по `PATH`, внутри недоверенного repository и с унаследованным environment. `git status`, `worktree add`, `commit`, `fetch` и `push` могли активировать repository configuration, hooks, filters или transport helpers до/во время update.

## Implementation Steps

1. Создать единый internal Git executor и перевести на него все production Git invocations.
2. Использовать approved absolute binary path и минимальный explicit environment.
3. Отключить repository/system/global executable configuration: hooks, fsmonitor, external diff, unsafe protocols/transports и environment overrides.
4. Сделать worktree/commit flow hook-free и добавить `--end-of-options`/strict ref validation там, где применимо.
5. Повторно проверить NUL-delimited staged name/status непосредственно перед commit.

## Definition Of Done

- [x] В production-коде нет прямых `exec.Command*(..., "git", ...)` вне hardened executor.
- [x] Repo-local hooks/config и hostile Git environment не могут породить child process.
- [x] Fetch/push используют только разрешённые transports и validated remote/ref arguments.
- [x] Existing scan/update/deploy behavior сохранён для нормальных repositories.
- [x] Security invariants документированы рядом с executor API.

## Regression Tests

- [x] Temporary repository с hook/helper marker: marker не создаётся для inspect/worktree/commit.
- [x] Hostile `PATH`, `GIT_CONFIG_*`, `GIT_SSH*`, `core.fsmonitor`, external diff и clean filter не достигают execution boundary.
- [x] Unsafe remote/ref values fail closed до transport I/O.
- [x] Local file-transport receive hook не запускается при push.

## Verification

- `docker compose run --rm test`
- `docker compose run --rm race`
- `docker compose run --rm lint`
- `git diff --check`
- static search: no direct production `exec.Command*(..., "git", ...)`

## Traceability

`16-07-26-app-harden-git-process-boundary` → F5-CRIT-001 → `internal/gitexec` / scanner / gitops / sandbox / task and deploy flows → hook/helper/filter marker regression suite.

[Short summary](../short/16-07-26-app-harden-git-process-boundary.md)
