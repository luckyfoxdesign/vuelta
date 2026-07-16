---
type: done_long
status: done
project: app
created: 2026-07-16
area:
  - security
related_code:
  - app/internal/configinit/init.go
  - app/internal/gitops/gitops.go
related_docs:
  - docs/wip/SECURITY_AUDIT_FABLE5.md
source:
  kind: observation
---

**Commits:**
- app `367ba33` — "fix: harden changed path allowlist"

# Fix Changed Path Allowlist Semantics

**Status:** done
**Finding:** F5-HIGH-006

## Goal

Сопоставлять разрешённые изменения только с нормализованными full repository-relative paths и повторно проверять staged set перед commit.

## Context

`pathAllowed` сравнивает pattern с basename, поэтому root default `package.json` разрешает `nested/package.json`. `Commit` затем выполняет `git add -A` без собственного recheck.

## Implementation Steps

1. Удалить basename fallback и определить Git-style slash path semantics.
2. Валидировать patterns: без absolute paths, traversal и OS-dependent ambiguity.
3. Сохранить explicit full-path glob support с документированными правилами.
4. Перед commit анализировать NUL-delimited staged name/status и file types по той же policy.
5. Исключить TOCTOU между diff check, staging и commit.

## Definition Of Done

- [x] Root filename pattern не разрешает nested same-basename file.
- [x] Explicit nested path/glob работает одинаково на supported platforms.
- [x] Rename/delete/symlink/mode/non-regular changes по-прежнему fail closed.
- [x] Commit не может staged/commit path, не прошедший final policy check.
- [x] Default paths configinit имеют однозначную root-only семантику.

## Regression Tests

- Table tests для root, nested, traversal, separators и globs.
- Temp Git repository: nested same-basename и post-check mutation отклоняются.
- NUL-containing/quoted Git status edge cases обрабатываются безопасно.

## Traceability

`16-07-26-app-fix-changed-path-allowlist` → F5-HIGH-006 → `pathAllowed/DiffCheck/Commit` → full-path and staged-recheck tests.

## Verification

- `docker compose run --rm test`
- `docker compose run --rm race`
- `docker compose run --rm lint`

[Short summary](../short/16-07-26-app-fix-changed-path-allowlist.md)
