---
type: task
status: done
project: app
created: 2026-07-16
area:
  - security
related_code:
  - app/egress/main.go
  - app/compose.yml
  - app/internal/egress/egress.go
related_docs:
  - docs/wip/SECURITY_AUDIT_FABLE5.md
source:
  kind: observation
---

**Commits:**
- app `f54e5df` — "fix: harden egress proxy"

# Harden Egress Proxy

**Status:** done
**Finding:** F5-MED-010

## Goal

Сделать registry egress exact host:port policy, запретить private-address resolution и ограничить connection/resource consumption.

## Context

CONNECT сохраняет caller-provided port, hostname allowlist разрешает все subdomains, hijacked tunnels не имеют idle/absolute timeout или concurrency cap, а proxy container не имеет runtime resource hardening.

## Implementation Steps

1. Перейти к exact host:port allowlist с явными HTTP/HTTPS rules.
2. Resolve destination и отклонять loopback/private/link-local/multicast/unspecified addresses; dial выполнять по проверенному resolved address.
3. Добавить request, dial, response, idle и absolute tunnel deadlines.
4. Запустить proxy как non-root read-only container с cap drop, no-new-privileges, CPU/memory/PID limits.

## Definition Of Done

- [x] Unexpected port/subdomain/private resolution fail closed.
- [x] CONNECT/HTTP paths имеют bounded time.
- [x] Client disconnect/cancellation не оставляет goroutine/connection.
- [x] Proxy container соответствует app container hardening baseline.
- [x] Registry operations продолжают работать только через declared endpoints.

## Regression Tests

- Loopback fake upstream проверяет allowed/denied ports и deadlines без Internet.
- Injected resolver возвращает private/mixed addresses; request отклоняется.
- Disconnect cleanup проверяется race-safe tests.

## Deferred

Connection/byte caps и расширенная DNS rebinding policy вынесены в optional подзадачу `docs/backlog/todo/security/16-07-26-app-egress-proxy-extended-limits.md`.

## Traceability

`16-07-26-app-harden-egress-proxy` → F5-MED-010 → `proxy.connect/forwardHTTP/allowed` → port/address/resource tests.

[Short summary](../short/16-07-26-app-harden-egress-proxy.md)
