**Commits:**
- app `f2b140a` — "fix: bound subprocess output"

---
type: task
status: done
project: app
created: 2026-07-16
area:
  - security
related_code:
  - app/internal/testrunner/testrunner.go
  - app/internal/localupdate/localupdate.go
  - app/internal/updater/updater.go
  - app/internal/vulnscan/vulnscan.go
  - app/internal/scheduler/scheduler.go
related_docs:
  - docs/wip/SECURITY_AUDIT_FABLE5.md
source:
  kind: observation
---

# Bound Subprocess Output

**Status:** done
**Last checked:** 2026-07-16
**Finding:** F5-MED-008

## Goal

Ограничить host memory consumption всех child process output paths и сохранить полезный bounded diagnostic tail.

## Context

Test runner, local manager, Docker scanners/updaters и scheduler использовали unbounded `bytes.Buffer`, `CombinedOutput` или `Output`. Container memory limits не ограничивают память host CLI.

## Implementation Steps

1. Создать общий capped/ring output collector с раздельными stdout/stderr limits.
2. Определить soft truncation и hard-stop policy для каждого command class.
3. Интегрировать cancellation/cleanup без утечки goroutines/processes.
4. Возвращать deterministic truncation metadata вместо полного raw output.
5. Сохранить запрет forwarding raw logs в notifications/autofix сверх prompt cap.

## Definition Of Done

- [x] Ни один untrusted child output sink не растёт без hard byte limit.
- [x] Limit применяется во время stream, а не после полного чтения.
- [x] Timeout/cap корректно завершает process tree/daemon operation по документированной policy.
- [x] Diagnostic tail bounded и явно помечен как truncated.
- [x] Sensitive output не попадает в logs/notifications.

## Regression Tests

- [x] In-memory fake process пишет больше cap: retained bytes bounded, marker deterministic.
- [x] Одновременные stdout/stderr и cancellation не deadlock/leak.
- [x] Малый нормальный output сохраняется без изменения.

## Verification

- `docker compose run --rm lint`
- `docker compose run --rm test`

## Traceability

`16-07-26-app-bound-subprocess-output` → F5-MED-008 → test/local/Docker/scheduler runners → capped stream tests.

[Short summary](../short/16-07-26-app-bound-subprocess-output.md)
