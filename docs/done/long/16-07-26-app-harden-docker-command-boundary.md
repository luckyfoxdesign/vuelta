---
type: task
status: done
project: app
created: 2026-07-16
area:
  - security
related_code:
  - app/internal/updater/updater.go
  - app/internal/vulnscan/vulnscan.go
  - app/internal/autofix/autofix.go
  - app/internal/testrunner/testrunner.go
  - app/internal/egress/egress.go
  - app/internal/deployworker/compose.go
  - app/internal/dockerexec/dockerexec.go
related_docs:
  - docs/wip/SECURITY_AUDIT_FABLE5.md
source:
  kind: observation
---

**Commits:**
- app `2751948` — "fix: harden docker command boundary"

# Harden Docker Command Boundary

**Status:** done
**Finding:** F5-HIGH-004

## Goal

Привязать все Docker operations к approved CLI binary, daemon/context и минимальному environment.

## Context

Production paths запускают `docker` по PATH и наследуют `DOCKER_HOST`, `DOCKER_CONTEXT`, `DOCKER_CONFIG`, TLS/proxy и credential-helper configuration. Preflight lookup не фиксирует последующий executable.

## Implementation Steps

1. Создать единый Docker executor interface для updater, scanner, autofix, tests, egress и deployworker.
2. Resolve approved absolute CLI path один раз; проверить owner и writable permissions.
3. Передавать minimal explicit environment, удаляя caller `DOCKER_*`, proxy и config overrides.
4. Перенести error redaction/output limits в общий boundary.

## Definition Of Done

- [x] Нет прямых production `exec.Command*(..., "docker", ...)` вне executor.
- [x] Hostile PATH/`DOCKER_HOST`/`DOCKER_CONTEXT`/`DOCKER_CONFIG` не влияют на target.
- [x] Credential helper/proxy configuration не наследуется неявно.
- [x] Existing Docker argv security flags сохранены.

## Regression Tests

- Injected resolver/runner получает exact absolute path и allowlisted env.
- Hostile Docker variables отсутствуют в child command.

## Deferred

Явный context/socket selection, валидация daemon identity/capabilities и разделение deploy/developer contexts вынесены в optional подзадачу `docs/backlog/todo/security/16-07-26-app-docker-context-identity.md`.

## Traceability

`16-07-26-app-harden-docker-command-boundary` → F5-HIGH-004 → all Docker command runners → hostile environment executor tests.

[Short summary](../short/16-07-26-app-harden-docker-command-boundary.md)
