---
type: task
status: todo
project: app
created: 2026-11-24
campaign: server-maintenance
task_id: SM-08
labels:
  - server-maintenance
area:
  - security
  - maintenance
related_code:
  - app/internal/vulnscan/
  - app/cmd/vuelta/
  - app/internal/scancontainer/
source:
  kind: discussion
---

# SM-08 — Скан готовых образов по immutable digest

**Status:** todo, not started
**Last checked:** 2026-11-24

## Goal

Проверять полный собранный образ по точному digest и отличать его результаты от реально работающей версии.

## Context

SM-04 исходно исключает собственные слои образа. Отдельная задача закрывает этот пробел: сборка и production могут иметь другие digest. Worker получает только разрешённый экспорт метаданных из SM-01, без доступа к серверу.

Зависимости: [SM-04](../../../done/long/03-10-26-app-vulnerability-focus.md).

## Non-goals

Не строить приложение в Vuelta, не деплоить, не монтировать Docker socket в scanner, не читать .env и ambient Docker credentials/config; mutable tag не считается проверкой production.

## Invariants

Вход — allowlisted registry repository@sha256 и platform. Сканировать ОС и языковые пакеты полного образа, включая добавленные при сборке слои; отсутствие metadata явно отражать в coverage. Выход содержит project/SHA/digest/platform/scan time/database freshness. Partial, stale DB и недоступный digest — явные ошибки. Private registry требует отдельного согласованного credential contract.

## Change Budget

Не более 6 production-файлов app/, 0 Go-зависимостей, 0 новых сервисов. Переиспользовать Trivy, контейнерную границу и схему findings; 0 generic scanner/registry framework.

## Verification

```bash
cd app
docker compose run --rm test
docker compose run --rm lint
docker compose run --rm build
```
Digest-pinned фикстуры: уязвимость в собственном слое, чистый образ, другая архитектура, недоступный digest, stale DB, неполные metadata и несовпадающие CI/production digest. JSON versioned; при изменении concurrent-кода также docker compose run --rm race.

## Implementation Steps

1. Зафиксировать image-input контракт и расширение findings после SM-04 фаза 1.
2. Реализовать через существующий scanner boundary; проверить ОС и языковые пакеты без потери собственных слоёв.
3. Проверить fixtures; описать CI-вызов и сравнение с экспортированным production digest для потребителя SM-06c.

## Done When

- [ ] Сканируется exact digest/platform полного образа, включая добавленные слои.
- [ ] JSON и coverage привязаны к версии; CI/production результаты сравнимы.
- [ ] Ошибки и неполнота не превращаются в clean success; различный digest не подтверждает production.
- [ ] Verification проходит; production secrets и деплой не используются.

## Related

[Индекс программы](README.md). Метка: `server-maintenance`.
