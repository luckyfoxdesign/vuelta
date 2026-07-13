---
type: task
status: done
project: app
created: 2026-07-13
area:
  - security
  - sandbox
  - testing
related_code:
  - app/internal/testrunner/testrunner.go
  - app/internal/testrunner/testrunner_test.go
  - app/testdata/fixtures/
related_docs:
  - docs/backlog/todo/13-07-26-app-init-f-runner-isolation.md
  - docs/backlog/todo/13-07-26-app-init-h-test-fixtures.md
source:
  kind: observation
---

**Commits:**
- app — no commit: `app/` is not a Git repository; deferred at the user's request. The implementation files exist on disk, uncommitted.

# Закрыть обходы Compose policy за пределы sandbox

## Goal

Профиль тестов может читать и монтировать только файлы внутри sandbox и не
может запустить небезопасный зависимый Compose-сервис.

## Context

Проверка принимала `compose_file` без проверки project-relative пути и
разрешала относительный volume source с `..`. Кроме того, анализировалась
только целевая service, хотя `docker compose run` может запускать её
зависимости.

## Implementation Steps

1. До запуска Docker строго валидировать compose file: project-relative
   regular file без symlink и без выхода через `..`.
2. Разбирать Compose-модель и отклонять relative bind mounts, canonical path
   которых находится вне sandbox; явно определить и проверить допустимые named
   volumes.
3. Рекурсивно применить policy к target service и всем сервисам из
   `depends_on`.
4. Добавить проверку небезопасных полей из части F, в том числе devices и
   capabilities, до вызова Docker.

## Definition Of Done

- [x] `../` и symlink в `compose_file` отклоняются до обращения к Docker.
- [x] Relative bind mount, разрешающий доступ за пределы sandbox, отклоняется.
- [x] Небезопасный dependency (`privileged`, host namespace, socket, env_file,
  devices или capabilities) отклоняется до обращения к Docker.
- [x] Добавлены table-driven tests и malicious fixtures из части H.

[Short summary](../short/13-07-26-app-fix-compose-policy-boundaries.md)
