---
type: task
status: done
project: app
created: 2026-07-13
area:
  - security
  - updater
  - sandbox
related_code:
  - app/internal/updater/updater.go
  - app/internal/updater/updater_stacks.go
related_docs:
  - docs/backlog/todo/13-07-26-app-init-c-safety.md
  - docs/backlog/todo/13-07-26-app-init-f-runner-isolation.md
source:
  kind: observation
---

**Commits:**
- app — no commit: `app/` is not a Git repository; folder-only changes explicitly authorized by the user.

# Устранить shell injection и усилить контейнер updater

## Goal

Версия npm-check-updates не может изменить исполняемую команду, а контейнеры
обновления соответствуют baseline изоляции workspace.

## Context

`NCUVersion` из конфигурации подставляется в строку `sh -c`; поле не
валидируется. Базовый `docker run` также запускает контейнер без non-root
пользователя, `no-new-privileges`, сброса capabilities и лимитов ресурсов.

## Implementation Steps

1. Убрать `sh -c`: передавать npx и npm как отдельные массивы аргументов.
2. Валидировать pinned version инструмента по строго определённому формату до
   выполнения команды; покрыть ошибочный ввод тестом.
3. Вынести безопасные параметры `docker run` в единый runner: non-root user,
   `no-new-privileges`, drop capabilities, ограничения CPU/RAM/PIDs и запрет
   доступа к socket/host namespaces.
4. Согласовать доступ к сети с policy части F и fail-closed поведением.

## Definition Of Done

- [x] Никакое значение `update.tools.npm_check_updates` не интерпретируется shell.
- [x] Тесты проверяют argv npx/npm и отклонение недопустимой версии.
- [x] Тест или command-level assertion фиксирует обязательные security flags
  контейнера updater.
- [x] Из sandbox недоступны host credentials, Docker socket и исходный Git worktree.

[Short summary](../short/13-07-26-app-fix-updater-command-isolation.md)
