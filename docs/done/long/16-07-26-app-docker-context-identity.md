---
type: task
status: done
project: app
created: 2026-07-16
area:
  - security
related_code:
  - app/internal/dockerexec/dockerexec.go
  - app/internal/dockerexec/endpoint_unix.go
  - app/internal/config/config.go
  - app/cmd/vuelta/docker.go
  - app/internal/deployworker/compose.go
  - app/acceptance/realengine_test.go
related_docs:
  - docs/wip/SECURITY_AUDIT_FABLE5.md
  - docs/done/long/16-07-26-app-harden-docker-command-boundary.md
  - docs/backlog/todo/17-07-26-app-real-engine-scan-acceptance-matrix.md
source:
  kind: observation
---

**Commits:**
- app `672c4a8` — "fix: bind docker commands to trusted endpoint"

# Docker Context And Daemon Identity

**Status:** done
**Parent:** `16-07-26-app-harden-docker-command-boundary` (F5-HIGH-004)

## Goal

Явно выбирать approved Docker context/socket, валидировать daemon identity/capabilities и разделить deploy/developer contexts.

## Context

Вынесено из основной задачи: после очистки child environment от
`DOCKER_HOST`/`DOCKER_CONTEXT`/`DOCKER_CONFIG` CLI по умолчанию использует
локальный socket, что закрывает основной вектор daemon hijack.

Живой scan на Docker Desktop macOS подтвердил, что implicit default не является
переносимым: hardened child искал `/var/run/docker.sock`, тогда как approved
daemon был доступен через Docker Desktop context `desktop-linux` и user socket.
Из-за пустого isolated `DOCKER_CONFIG` даже `docker network inspect` завершился
generic `docker command failed`. Временный explicit socket wrapper подтвердил,
что остальные egress checks работоспособны.

Это больше не optional defense-in-depth: явный trusted endpoint нужен и для
security, и для базовой совместимости. Реализация не должна копировать/read
ambient Docker config, credential helpers или принимать inherited `DOCKER_*`.

## Implementation Steps

1. Добавить explicit trusted endpoint/transport configuration и безопасный
   onboarding для Linux Docker Engine и Docker Desktop macOS; не использовать
   ambient context discovery как источник authority.
2. Явно задавать approved local socket/endpoint в executor вместо implicit
   default. Endpoint validation, ownership/permissions и error redaction входят
   в boundary contract.
3. Определить и проверять ожидаемую daemon identity/capabilities (server
   version, OS/architecture, security options и required API behavior).
4. Разделить deploy и developer endpoints конфигурационно.
5. Добавить actionable diagnostics для missing/inaccessible endpoint без вывода
   Docker config, credentials или environment.

## Definition Of Done

- [x] Executor всегда указывает explicit socket через `--host`.
- [x] Docker Desktop macOS проходит live real-engine smoke через user socket без
  system-wide symlink и ambient Docker config; тот же typed acceptance contract
  поддерживает Linux `/var/run/docker.sock`, а полный live Linux matrix остаётся
  в `17-07-26-app-real-engine-scan-acceptance-matrix`.
- [x] Inherited `DOCKER_HOST`, `DOCKER_CONTEXT`, `DOCKER_CONFIG`, TLS/proxy
  variables и credential helpers не меняют approved endpoint.
- [x] Unexpected daemon identity fail closed.
- [x] Deploy и developer contexts разделены и документированы.

## Regression Tests

- Injected runner проверяет explicit socket argument.
- Fake daemon identity responses с неожиданными ID, version, platform, API и
  security options отклоняются без реального Docker.
- Real-engine acceptance использует Docker Desktop user socket и Linux system
  socket через один typed endpoint contract.

## Verification

- `docker compose run --rm test`
- `docker compose run --rm race`
- `docker compose run --rm lint`
- Docker Desktop explicit-socket identity probe with an empty isolated config
- `TestRealEngineDockerEndpointIdentity` through the mounted Docker Desktop user socket
- `git diff --check`

## Traceability

`16-07-26-app-docker-context-identity` → F5-HIGH-004 (deferred scope) → Docker executor → context/identity tests.

[Short summary](../short/16-07-26-app-docker-context-identity.md)
