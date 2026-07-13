---
type: task
status: done
project: app
created: 2026-07-13
area:
  - deploy
  - cli
  - ops
related_code:
  - app/cmd/vuelta/main.go
  - app/deploy/com.vuelta.run.plist
  - app/deploy/vuelta.service
  - app/deploy/vuelta.timer
  - app/internal/config/config.go
  - app/internal/gitops/gitops.go
  - app/internal/logging/logging.go
  - app/internal/notify/notify.go
  - app/internal/pipeline/pipeline.go
  - app/internal/tasks/tasks.go
---

**Commits:**
- app — no commit: `app/` has no Git repository; at the user's direction its changes remain on disk as an uncommitted working folder.

# ТЗ: vuelta — часть D. Деплой-задача, уведомления, CLI, планировщик, логирование

Часть общего ТЗ на `vuelta` (см. [[Related]]). Описывает всё, что происходит после успешного пайплайна (часть B): сигнал на деплой, уведомления, CLI-поверхность инструмента, внешний планировщик запуска и логирование.

## 9. Задача на деплой

`vuelta` создаёт **deploy-кандидат**, но не исполняет деплой. Исполнитель и rollback определяет часть G. Кандидат всегда привязан к одобренному `commit_sha` и immutable `image_digest`; «передеплоить текущую ветку» недопустимо.

Два транспорта (задаются в конфиге, `deploy_task.mode`):

- **`git_tag`**: после успешного push approved commit создать signed annotated tag `deploy-pending/<project-name>-<timestamp>` непосредственно на этом SHA. Сервер принимает только tag из allowlisted remote, проверяет подпись и сопоставляет его с manifest/artifact digest.
- **`queue_file`**: добавить JSON-строку в `tasks.jsonl` (append-only). Запись имеет версионированную схему: `id`, `project`, `commit_sha`, `image_digest`, `manifest_digest`, `timestamp`, `status: pending`, `attempt: 0`. Способ защищённой доставки очереди на сервер определяется частью G; локальный файл сам по себе не считается доставленным кандидатом.

Кандидат создаётся только после protected merge либо в явно включённом `direct_branch` режиме. Для review-ветки `vuelta run` кандидата не создаёт; оператор вызывает `vuelta deploy enqueue --project NAME --commit SHA` после ревью и merge. Создание кандидата идемпотентно по `project + commit_sha + image_digest`.

## 10. Уведомления

Модуль `notify` — общий интерфейс `Notifier.Send(message string) error`, реализации: `WebhookNotifier` (POST JSON), `TelegramNotifier` (Bot API `sendMessage`). Если ни один канал не сконфигурирован — уведомления пишутся только в лог (stdout/файл), ошибок не возникает.

Формат summary-сообщения:
```
vuelta run завершён: 13.07.2026 15:04
✅ обновлено и запушено: api-service, worker-service
⏭  без изменений: frontend-app
⚠️ автофикс применён: billing-service
❌ провал тестов, откачено: legacy-cron
🛑 CVE-блок (≥ fail_on_severity): auth-service
```

В webhook/Telegram отправляются только summary и краткие статусы — логи тестов и диффы в уведомления не включаются (в них попадают переменные окружения и строки подключения; см. часть C, раздел 15). Полные логи остаются в локальном файле (раздел 14). При логировании ошибок доставки `webhook_url` редактируется.

## 11. CLI-команды

```
vuelta run                  # полный прогон по всем воркспейсам из конфига
vuelta run --project NAME   # прогон только для одного проекта
vuelta run --dry-run        # апдейт+тесты без commit/push/задачи (для отладки)
vuelta scan                 # только CVE-скан по всем воркспейсам, без апдейта
vuelta config validate      # проверка config.yaml
vuelta tasks list           # показать текущие незакрытые deploy-задачи (для queue_file режима)
vuelta deploy enqueue --project NAME --commit SHA  # создать кандидат только для already-approved commit
```

Коды выхода: `0` — всё ок или нечего делать, `1` — были провалы по одному или нескольким проектам (для использования в мониторинге), `2` — ошибка конфигурации/окружения.

`vuelta config validate` дополнительно предупреждает, если права файла конфига не `0600` (см. часть A, раздел 5).

## 13. Планировщик (не часть бинарника, но часть деплоя инструмента)

Инструмент разрабатывается и тестируется как обычный CLI. Отдельно (не в коде Go/Rust, а в виде конфиг-файлов, которые нужно приложить в репозиторий как `deploy/`) — примеры:

- **macOS**: `deploy/com.vuelta.run.plist` для `launchd`, `StartCalendarInterval` — например, ежедневно в 03:00.
- **Linux (сервер, если понадобится запускать и там)**: `deploy/vuelta.service` + `deploy/vuelta.timer` для `systemd`.

## 14. Логирование

Структурированные логи (уровень `INFO`/`WARN`/`ERROR`) в `~/.local/state/vuelta/vuelta.log` (ротация — простое ограничение по размеру, без внешних зависимостей типа logrotate). Формат — человекочитаемый текст с таймстампами; допустим `--json-logs` флаг для машинной обработки. Отдельная audit-запись на проект включает base SHA, commit SHA, изменённые allowlisted пути, pre/post security summary, alert IDs, image digest и идентификатор deploy-кандидата.

Каталог логов создаётся с правами `0700`, файл — `0600`: в полный лог попадает вывод тестов, который может содержать чувствительные данные. Секреты (`webhook_url`, `bot_token`) в лог не пишутся ни на одном уровне логирования.

## Related

- Part A (конфиг `deploy_task`/`notify`): `docs/backlog/todo/13-07-26-app-init-a-core.md`
- Part B (шаг 9 пайплайна создаёт deploy-задачу): `docs/backlog/todo/13-07-26-app-init-b-pipeline.md`
- Part C (редактирование секретов в уведомлениях/логах, раздел 15): `docs/backlog/todo/13-07-26-app-init-c-safety.md`
- Part E (критерии приёмки #1, #5, #7): `docs/backlog/todo/13-07-26-app-init-e-acceptance.md`
- Part F (sandbox, из которого приходит проверенный результат): `docs/backlog/todo/13-07-26-app-init-f-runner-isolation.md`
- Part G (исполнение deploy-кандидата): `docs/backlog/todo/13-07-26-app-init-g-production-deploy.md`
- Part H (fixtures для локальной проверки CLI/уведомлений): `docs/backlog/todo/13-07-26-app-init-h-test-fixtures.md`
- Part I (локальный bootstrap и runbook): `docs/backlog/todo/13-07-26-app-init-i-local-bootstrap.md`

[Short summary](../short/13-07-26-app-init-d-deploy-notify.md)
