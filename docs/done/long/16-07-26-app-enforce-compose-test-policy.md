---
type: done_long
status: done
project: app
created: 2026-07-16
area:
  - security
related_code:
  - app/internal/testrunner/testrunner.go
  - app/internal/config/config.go
related_docs:
  - docs/wip/SECURITY_AUDIT_FABLE5.md
source:
  kind: observation
---

**Commits:**
- app `2a30fed` — "fix: enforce validated compose test model"

# Enforce Compose Test Policy On The Executed Model

**Status:** done
**Finding:** F5-CRIT-002

## Goal

Гарантировать, что Docker Compose исполняет ровно ту модель, которая прошла security validation, и не строит недоверенные Dockerfiles.

## Context

Policy декодирует partial raw YAML, игнорирует неизвестные поля, проверяет строки до interpolation и разрешает `build`, анализируя только `context`. Docker Compose затем интерпретирует исходный файл и все подробные build/service attributes.

## Implementation Steps

1. Запретить `build` для repository-controlled test services; требовать digest-pinned prebuilt image.
2. Ввести строгую allowlist schema/model с отклонением неизвестных fields на всех уровнях.
3. Запретить interpolation/host inheritance во всех security-sensitive fields и выполнять normalization только с sanitized environment без env files.
4. Запретить weakening `security_opt`, host namespaces, socket/SSH/secrets/additional contexts, include/extends и неразрешённые service capabilities.
5. Записывать провалидированную normalized model во временный файл и передавать его в `docker compose -f` вместо исходного YAML.

## Definition Of Done

- [x] Repository-controlled test profile не может инициировать Docker build.
- [x] Unknown/interpolated Compose fields fail closed.
- [x] Исполняемый файл является сериализацией проверенной модели, а не исходным YAML.
- [x] Runtime service остаётся non-root, resource-limited, internal-network-only и без host/socket access.
- [x] Policy errors не раскрывают environment values.

## Regression Tests

- Parser fixtures отклоняют build-only service, detailed build attributes, interpolation в `pid`/`user`, extra `security_opt` и unknown service field.
- Socket/SSH/additional-context fixtures отклоняются без Docker execution.
- Digest-pinned minimal service проходит static validation.

## Traceability

`16-07-26-app-enforce-compose-test-policy` → F5-CRIT-002 → `testrunner.Run/checkPolicy/checkBuildContext` → fail-closed Compose fixture suite.

## Verification

- `docker compose run --rm test`
- `docker compose run --rm race`
- `docker compose run --rm lint`

[Short summary](../short/16-07-26-app-enforce-compose-test-policy.md)
