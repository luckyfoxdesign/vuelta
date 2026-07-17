---
type: task
status: todo
project: app
created: 2026-07-16
area:
  - architecture
  - security
  - containers
related_code:
  - app/internal/dockerexec
  - app/internal/scanner/scanner.go
  - app/internal/egress/egress.go
  - app/internal/updater/updater.go
  - app/internal/updater/updater_docker_image.go
  - app/internal/vulnscan/vulnscan.go
  - app/internal/autofix/autofix.go
  - app/internal/testrunner/testrunner.go
  - app/internal/deployworker/compose.go
  - app/internal/pipeline/pipeline.go
  - app/cmd/vuelta
related_docs:
  - docs/done/long/16-07-26-app-harden-docker-command-boundary.md
  - docs/done/long/13-07-26-app-fix-compose-policy-boundaries.md
  - docs/backlog/todo/security/16-07-26-app-docker-context-identity.md
source:
  kind: discussion
---

# Migrate Docker Backend To Official SDKs

**Status:** todo, not started

## Goal

Заменить все production-вызовы Docker CLI и `internal/dockerexec` на отдельную container subsystem без запуска `docker` child processes. Прямые операции Docker Engine перевести на поддерживаемые Moby API/client modules; Compose flows реализовать через официальный Compose SDK либо через документированную трансляцию поддерживаемого Compose subset в типизированные Engine API requests.

Production binary после миграции не должен требовать установленный Docker CLI или Compose plugin. Внешним privileged boundary остаётся явно выбранный Docker Engine daemon.

## Context

Hardened `internal/dockerexec` устранил немедленные `PATH` и inherited-environment risks, но приложение по-прежнему строит argv, парсит CLI output и зависит от Docker CLI/Compose behavior. При этом текущие вызовы относятся к двум разным подсистемам:

- updater, vulnerability scan, autofix и egress используют image/container/network Engine operations;
- test runner и deploy worker зависят от Compose project/service lifecycle semantics.

Миграция не должна превращаться в библиотечный аналог `Run(args...)`. Новая граница должна описывать domain operations и security policy типами. Engine client нельзя создавать из ambient environment: endpoint, transport, API negotiation, registry credentials и daemon policy задаются явно из trusted application configuration.

Compose остаётся отдельной security boundary. SDK parsing сам по себе не делает недоверенный Compose безопасным: существующая strict allowlist, normalized model и запреты на privileged containers, host namespaces, unsafe mounts, devices, capabilities, interpolation и implicit environment должны сохраниться до первого daemon call.

## Architecture Target

1. `internal/containerengine` предоставляет узкие операции вроде `PullImage`, `InspectImage`, `CreateContainer`, `StartContainer`, `WaitContainer`, `ContainerLogs`, `RemoveContainer`, `InspectNetwork` и `InspectContainer`. Generic command/argv API запрещён.
2. Engine backend использует актуальные стабильные `github.com/moby/moby/client` и `github.com/moby/moby/api` modules с pinned versions и controlled API negotiation.
3. `internal/compose` отвечает только за validated project/service operations, нужные test runner и deploy worker. Он не принимает произвольные CLI flags или environment map.
4. Compose implementation выбирается после compatibility spike:
   - официальный Compose SDK end-to-end, если он позволяет выполнить только уже проверенную in-memory model без повторного чтения YAML, `.env`, host environment или Docker config;
   - ограниченная трансляция approved Compose model в Engine API, если это даёт меньшую и лучше проверяемую execution surface.
5. Docker endpoint создаётся через explicit trusted transport. `FromEnv`, implicit Docker contexts, ambient proxy/TLS settings и credential-helper discovery не используются.

## Implementation Steps

1. Инвентаризировать текущие `dockerexec.Request` и составить compatibility matrix: image pull/inspect, digest resolution, ephemeral containers, mounts, working directory, stdin/stdout/stderr, exit status, cancellation, cleanup, egress network, Compose test run, deploy/up/inspect и rollback.
2. Проверить актуальные версии Moby client/API и Compose SDK, advisories, Go version support и dependency impact. Зафиксировать выбор Compose backend и residual limitations в architecture decision.
3. Создать explicit daemon configuration и transport factory: approved local socket/endpoint, bounded timeouts, API negotiation policy, connection error redaction и optional daemon identity/capability checks. Не использовать ambient `DOCKER_*`, proxy или Docker config.
4. Реализовать `internal/containerengine` и fake/in-memory boundary для tests. Stream demultiplexing, output limits, cancellation, wait and cleanup semantics должны быть частью API contract, а не call-site convention.
5. Перевести scanner preflight, egress inspection, Docker image digest resolver, updater, vulnerability scanner и autofix на typed Engine operations.
6. Выделить approved Compose model из `testrunner` в отдельную subsystem, сохранив strict parsing и policy validation. Передавать backend только валидированную in-memory model; не разрешать повторную загрузку исходного repository YAML или implicit `.env`.
7. Перевести test runner на Compose backend с эквивалентными resource limits, dependency behavior, output tail, timeout, container termination and cleanup guarantees.
8. Перевести deploy worker на typed pull/current-digest/deploy/rollback operations. Сохранить immutable `repository@sha256` policy, `--no-build`/`--no-deps` semantics и работу только с allowlisted project/service.
9. Перевести pipeline dependencies и CLI preflight с проверки Docker executable на проверку доступности и identity approved daemon.
10. Удалить `internal/dockerexec`, production `exec.Command*(..., "docker", ...)`, CLI output parsers и runtime requirement Docker CLI/Compose plugin; обновить `PROJECT_MAP.md` и architecture docs.

## Definition Of Done

- [ ] Production binary не запускает Docker CLI и не требует `docker` executable или Compose plugin для scan/update/run/deploy flows.
- [ ] `internal/dockerexec` удалён; container operations доступны только через typed `internal/containerengine` и validated `internal/compose` APIs.
- [ ] Ни одна новая subsystem не предоставляет generic argv, arbitrary flags, arbitrary environment или shell-command API.
- [ ] Engine endpoint/transport задаётся явно; hostile `PATH`, `DOCKER_HOST`, `DOCKER_CONTEXT`, `DOCKER_CONFIG`, TLS/proxy variables и credential helpers не меняют daemon или request behavior.
- [ ] Approved daemon identity/capabilities проверяются до privileged operations; developer и deploy endpoints можно разделить конфигурационно.
- [ ] Registry authentication передаётся через explicit credential provider, не логируется и не читается неявно из Docker config.
- [ ] Compose backend выполняет только проверенную in-memory model и не перечитывает repository Compose YAML, `.env` или host environment после policy validation.
- [ ] Existing Compose allowlist и sandbox invariants сохранены; unsafe model fail closed до первого Engine API request.
- [ ] Cancellation ограничивает network/stream waits и гарантирует cleanup созданных Vuelta containers/resources; orphaned workload не остаётся после timeout.
- [ ] Image pull, digest inspection, updater/vulnscan/autofix containers, egress checks, test execution, deploy and rollback сохраняют текущее нормальное поведение на supported platforms.
- [ ] Dependency versions, advisories, compatibility limitations и upgrade policy документированы.

## Regression Tests

- Hostile `PATH` и `DOCKER_*`/proxy/TLS environment не меняют endpoint, transport или requests fake Engine server.
- Unexpected daemon identity, unsupported API version или missing required capability fail closed до container/image mutation.
- Fake Engine API проверяет exact typed requests для pull, inspect, create, start, wait, logs and remove; disallowed mounts, namespaces, capabilities and mutable deploy tags невозможно выразить через public API.
- Registry auth test подтверждает explicit credential delivery и отсутствие credentials в errors/logs; unavailable credentials fail closed до pull.
- Stream fixtures покрывают multiplexed stdout/stderr, bounded output, oversized output, non-zero exit, cancellation and stalled connections.
- Timeout/cancellation tests подтверждают stop/remove cleanup и отсутствие orphaned test/updater/scanner containers.
- Existing malicious Compose fixtures отклоняются до Engine request; validated model test подтверждает отсутствие повторного чтения YAML, `.env` и environment interpolation.
- Compose parity tests покрывают test service/dependencies, project naming, networks/volumes, immutable deploy, current digest discovery, health failure and rollback.
- Acceptance suite запускает production flows в environment с доступным fake/real Engine socket, но без Docker CLI и Compose plugin.

## Migration Safety

- Сначала добавить typed backend и parity/security suite, затем переключать call sites по одному. `dockerexec` удалять только после подтверждения всех flows.
- Не оставлять скрытый production fallback на Docker CLI: unsupported SDK/Compose behavior должно fail closed и быть задокументировано.
- Не ослаблять Compose allowlist ради SDK compatibility и не передавать SDK исходный repository YAML после validation.
- Docker socket сохраняет высокий уровень привилегий даже без CLI; library migration устраняет process/CLI surface, но не заменяет daemon isolation и least-privilege policy.
- Зависимости pin-ятся и проверяются на advisories; крупный Compose SDK dependency graph должен быть явно оправдан по сравнению с restricted Engine translation.

## Traceability

`16-07-26-app-migrate-docker-backend-to-sdk` → hardened Docker CLI boundary replacement → typed Engine and Compose subsystems → no production Docker child process.
