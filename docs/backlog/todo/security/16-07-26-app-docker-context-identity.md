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
  - docs/done/long/16-07-26-app-harden-docker-command-boundary.md
  - docs/backlog/todo/17-07-26-app-real-engine-scan-acceptance-matrix.md
source:
  kind: observation
---

# Docker Context And Daemon Identity

**Status:** todo, confirmed compatibility blocker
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

- [ ] Executor всегда указывает explicit context/socket.
- [ ] Docker Desktop macOS и Linux Docker Engine проходят real scan smoke test
  без system-wide socket symlink и без чтения ambient Docker config.
- [ ] Inherited `DOCKER_HOST`, `DOCKER_CONTEXT`, `DOCKER_CONFIG`, TLS/proxy
  variables и credential helpers не меняют approved endpoint.
- [ ] Unexpected daemon identity fail closed.
- [ ] Deploy и developer contexts разделены и документированы.

## Regression Tests

- Injected runner проверяет explicit context argument.
- Fake daemon identity response с неожиданными полями отклоняется без реального Docker.
- Real-engine acceptance проверяет Docker Desktop user socket и Linux system
  socket через один typed endpoint contract.

## Traceability

`16-07-26-app-docker-context-identity` → F5-HIGH-004 (deferred scope) → Docker executor → context/identity tests.
