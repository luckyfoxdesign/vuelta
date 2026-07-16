---
type: task
status: todo
project: app
created: 2026-07-16
area:
  - security
related_code:
  - app/internal/updater/updater.go
  - app/internal/deployworker/compose.go
related_docs:
  - docs/wip/SECURITY_AUDIT_FABLE5.md
  - docs/backlog/todo/16-07-26-app-harden-docker-command-boundary.md
source:
  kind: observation
---

# Docker Context And Daemon Identity (Optional)

**Status:** todo, optional follow-up
**Parent:** `16-07-26-app-harden-docker-command-boundary` (F5-HIGH-004)

## Goal

Явно выбирать approved Docker context/socket, валидировать daemon identity/capabilities и разделить deploy/developer contexts.

## Context

Вынесено из основной задачи: после очистки child environment от `DOCKER_HOST`/`DOCKER_CONTEXT`/`DOCKER_CONFIG` CLI по умолчанию использует локальный socket, что закрывает основной вектор daemon hijack. Явная привязка к context и проверка daemon identity — defense-in-depth с отдельным механизмом и критериями.

## Implementation Steps

1. Явно задавать approved local context/socket в executor вместо implicit default.
2. Определить и проверять ожидаемую daemon identity/capabilities (server version, security options).
3. Разделить deploy и developer contexts конфигурационно.

## Definition Of Done

- [ ] Executor всегда указывает explicit context/socket.
- [ ] Unexpected daemon identity fail closed.
- [ ] Deploy и developer contexts разделены и документированы.

## Regression Tests

- Injected runner проверяет explicit context argument.
- Fake daemon identity response с неожиданными полями отклоняется без реального Docker.

## Traceability

`16-07-26-app-docker-context-identity` → F5-HIGH-004 (deferred scope) → Docker executor → context/identity tests.
