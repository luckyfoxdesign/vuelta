---
type: task
status: todo
project: app
created: 2026-07-16
area:
  - security
related_code:
  - app/internal/scanner/scanner.go
  - app/internal/gitops/gitops.go
  - app/internal/sandbox/sandbox.go
  - app/internal/tasks/tasks.go
  - app/internal/deployworker/tag.go
related_docs:
  - docs/wip/SECURITY_AUDIT_FABLE5.md
source:
  kind: observation
---

# Harden Git Process Boundary

**Status:** todo, not started  
**Finding:** F5-CRIT-001

## Goal

Исключить выполнение repo-controlled Git hooks/helpers и подмену Git binary/environment во всех scan, update, task и deploy flows.

## Context

Сейчас Git запускается по `PATH`, внутри недоверенного repository и с унаследованным environment. `git status`, `worktree add`, `commit`, `fetch` и `push` могут активировать repository configuration, hooks или transport helpers до/во время update.

## Implementation Steps

1. Создать единый internal Git executor и перевести на него все production Git invocations.
2. Использовать approved absolute binary path и минимальный explicit environment.
3. Отключить repository/system/global executable configuration: hooks, fsmonitor, external diff, unsafe protocols/transports и environment overrides.
4. Сделать worktree/commit flow hook-free и добавить `--end-of-options`/strict ref validation там, где применимо.
5. Повторно проверить NUL-delimited staged name/status непосредственно перед commit.

## Definition Of Done

- [ ] В production-коде нет прямых `exec.Command*(..., "git", ...)` вне hardened executor.
- [ ] Repo-local hooks/config и hostile Git environment не могут породить child process.
- [ ] Fetch/push используют только разрешённые transports и validated remote/ref arguments.
- [ ] Existing scan/update/deploy behavior сохранён для нормальных repositories.
- [ ] Security invariants документированы рядом с executor API.

## Regression Tests

- Temporary repository с hook/helper, создающим marker только в `t.TempDir`: marker не создаётся для status/worktree/commit.
- Hostile `PATH`, `GIT_CONFIG_*`, `GIT_SSH*`, `core.fsmonitor` и external diff не достигают execution boundary.
- Unsafe remote/ref values fail closed без network access.

## Traceability

`16-07-26-app-harden-git-process-boundary` → F5-CRIT-001 → `scanner.runGit` / `gitops.runGit` / `sandbox.Create` → hook/helper marker regression suite.
