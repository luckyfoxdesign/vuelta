---
type: task
status: todo
project: app
created: 2026-07-16
area:
  - security
related_code:
  - app/egress/main.go
related_docs:
  - docs/wip/SECURITY_AUDIT_FABLE5.md
  - docs/backlog/todo/16-07-26-app-harden-egress-proxy.md
source:
  kind: observation
---

# Egress Proxy Extended Limits (Optional)

**Status:** todo, optional follow-up
**Parent:** `16-07-26-app-harden-egress-proxy` (F5-MED-010)

## Goal

Добавить resource caps и расширенную DNS rebinding policy поверх базового hardening egress proxy.

## Context

Вынесено из основной задачи: proxy доступен только из внутренней сети update-контейнера, поэтому connection/byte caps защищают в основном от самого себя. Ядро риска (arbitrary ports, private addresses, отсутствие deadlines, unhardened container) закрывает parent task; отклонение private-адресов при dial уже покрывает основной вектор rebinding.

## Implementation Steps

1. Ограничить global/per-host concurrent connections.
2. Ограничить copied bytes per tunnel и HTTP body sizes.
3. Определить полную DNS rebinding policy: pin resolved address на время connection, TTL handling.

## Definition Of Done

- [ ] Connection/byte caps применяются к CONNECT и HTTP paths.
- [ ] Превышение cap закрывает connection с bounded error.
- [ ] Re-resolution во время активного connection не меняет destination.

## Regression Tests

- Concurrency/byte caps проверяются race-safe tests с loopback fake upstream.
- Injected resolver меняет ответ между resolve и dial; connection использует pinned address.

## Traceability

`16-07-26-app-egress-proxy-extended-limits` → F5-MED-010 (deferred scope) → `proxy.connect/forwardHTTP` → cap/rebinding tests.
