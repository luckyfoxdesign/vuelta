---
type: task
status: todo
project: app
created: 2026-07-16
area:
  - security
related_code:
  - app/internal/localupdate/localupdate.go
  - app/cmd/vuelta/scan.go
related_docs:
  - docs/wip/SECURITY_AUDIT_FABLE5.md
  - docs/backlog/todo/16-07-26-app-harden-local-tool-resolution.md
source:
  kind: observation
---

# Local Tool Approved Install Roots (Optional)

**Status:** todo, optional follow-up
**Parent:** `16-07-26-app-harden-local-tool-resolution` (F5-HIGH-005)

## Goal

Ограничить local tool resolution явным списком approved absolute install roots по поддерживаемым ОС с полной проверкой symlink chain и parent directories.

## Context

Вынесено из основной задачи: local mode требует явного `--execution local`, оператор сознательно доверяет своему PATH. После базовых проверок (вне project, не writable binary, чистый child env) остаточный риск — доверенный на вид, но подменённый root. Матрица install roots по ОС (Homebrew, system paths, corepack и т.д.) — заметный объём поддержки.

## Implementation Steps

1. Определить approved absolute install roots для macOS/Linux (system package paths, Homebrew prefix).
2. Проверять canonical symlink chain: каждый link и итоговый target внутри approved root.
3. Проверять ownership и group/world writability всех parent directories до root.
4. Документировать platform-specific roots и процедуру их расширения.

## Definition Of Done

- [ ] Binary вне approved roots отклоняется даже при immutable permissions.
- [ ] Symlink chain, выходящий из approved root, отклоняется.
- [ ] Writable parent directory в chain — fatal error.
- [ ] Platform-specific roots документированы и tested.

## Regression Tests

- Fake LookPath для approved root, unapproved root и symlink-escape cases.
- Temp directory tree с writable parent отклоняется.

## Traceability

`16-07-26-app-local-tool-approved-roots` → F5-HIGH-005 (deferred scope) → `Service.systemBinary` → approved-root provenance tests.
