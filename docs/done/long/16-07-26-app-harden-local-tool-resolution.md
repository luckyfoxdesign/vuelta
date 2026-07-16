---
type: task
status: done
project: app
created: 2026-07-16
area:
  - security
related_code:
  - app/internal/localexec/localexec.go
  - app/internal/localupdate/localupdate.go
  - app/cmd/vuelta/scan.go
related_docs:
  - docs/wip/SECURITY_AUDIT_FABLE5.md
source:
  kind: observation
---

**Commits:**
- app `3c83346` — "fix: harden local tool execution"

# Harden Local Tool Resolution

**Status:** done
**Finding:** F5-HIGH-005

## Goal

Разрешать host local mode/scanners только с доверенными package-manager и scanner binaries и изолированным child environment.

## Context

Текущая provenance check запрещает binary только внутри target project. Любой другой writable PATH directory принимается; manager child сохраняет caller PATH, а local scanner наследует весь environment.

## Implementation Steps

1. Определить allowlist tool names.
2. Проверять canonical path: binary вне target project и не group/world-writable.
3. Удалить caller PATH/secrets/config variables из child environment.
4. Создавать private `0700` HOME/cache/temp tree на invocation и очищать его.
5. Применить общий output cap/cancellation policy.

## Definition Of Done

- [x] Binary из project или group/world-writable binary отклоняется.
- [x] Binary исполняется по canonical absolute path.
- [x] Child не получает caller PATH, credentials, proxies и tool-specific config variables.
- [x] Local mode остаётся явным и не становится fallback для registered workspace.

## Regression Tests

- Fake LookPath для project, writable binary и обычного system root; runner не исполняет реальный binary.
- Captured child env не содержит hostile variables.
- Private HOME имеет ожидаемые permissions и lifecycle.

## Deferred

Approved absolute install roots по ОС и проверка symlink chain/parent directory ownership вынесены в optional подзадачу `docs/backlog/todo/security/16-07-26-app-local-tool-approved-roots.md`.

## Traceability

`16-07-26-app-harden-local-tool-resolution` → F5-HIGH-005 → `Service.systemBinary/cleanEnvironment/localScannerCommand` → provenance/environment tests.

[Short summary](../short/16-07-26-app-harden-local-tool-resolution.md)
