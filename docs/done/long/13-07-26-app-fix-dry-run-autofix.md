**Commits:**
- app `n/a` — "repository metadata unavailable; changes applied without a commit"

---
type: task
status: todo
project: app
created: 2026-07-13
area:
  - pipeline
  - safety
related_code:
  - app/internal/pipeline/pipeline.go
related_docs:
  - docs/backlog/todo/13-07-26-app-init-b-pipeline.md
  - docs/backlog/todo/13-07-26-app-init-c-safety.md
  - docs/backlog/todo/13-07-26-app-init-d-deploy-notify.md
source:
  kind: observation
---

# Исправить commit/push после autofix в dry-run

## Goal

`vuelta run --dry-run` не должен изменять Git-историю, создавать remote-ветки
или deploy-кандидаты ни в одном пути выполнения, включая успешный autofix.

## Context

Сейчас успешный повторный тест после autofix сразу вызывает
`finishAfterAutofix`, который выполняет commit и push до общей проверки
`dryRun`.

## Implementation Steps

1. Перестроить ветвление пайплайна так, чтобы dry-run останавливался после
   update, policy/security checks и тестов, независимо от результата autofix.
2. Сохранить в dry-run структурированный результат, явно указывающий, был ли
   autofix применён в sandbox.
3. Проверить, что обычный autofix по-прежнему пушится только в review-ветку.

## Definition Of Done

- [x] Тест покрывает `dryRun=true`, неуспешный первый тест и успешный retry после autofix.
- [x] Тест доказывает отсутствие новых commit и refs `vuelta/deps/`/`vuelta/autofix/` на remote.
- [x] Обычный успешный autofix сохраняет review-only поведение.

[Short summary](../short/13-07-26-app-fix-dry-run-autofix.md)
