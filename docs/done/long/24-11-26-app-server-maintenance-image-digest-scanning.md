**Commits:**
- app `3552b37` — "feat: scan complete published images by immutable digest"

---
type: done_long
status: done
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

**Status:** done; verification passed, app commit recorded
**Last checked:** 2026-11-26

## Goal

Проверять полный собранный образ по точному digest и отличать его результаты от реально работающей версии.

## Context

SM-04 исходно исключает собственные слои образа. Отдельная задача закрывает этот пробел: сборка и production могут иметь другие digest. Worker получает только разрешённый экспорт метаданных из SM-01, без доступа к серверу.

Зависимости: [SM-04](03-10-26-app-vulnerability-focus.md).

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

- [x] Сканируется exact digest/platform полного образа, включая добавленные слои.
- [x] JSON и coverage привязаны к версии; CI/production результаты сравнимы.
- [x] Ошибки и неполнота не превращаются в clean success; различный digest не подтверждает production.
- [x] Verification проходит; production secrets и деплой не используются.

## Implementation outcome — 2026-11-26

- Added `vuelta scan image`: bounded versioned JSON metadata on stdin, explicit exact repository allowlist, immutable digest/platform, full OS/library Trivy scan and existing structured findings.
- Separate report includes project/SHA/image/platform, scan time, verified vulnerability DB timestamp, coverage and optional comparison to the production metadata export. `matches_export` is only metadata equality, never live deployment/provenance attestation.
- Missing inventory, EOL OS, mismatched metadata, unavailable digest, invalid/stale database and cleanup failures cannot return clean success. Images lacking either OS or language inventories conservatively return partial.
- Reused scanner/container/egress/database boundaries; added non-root ephemeral Java cache storage and an empty Docker credential path. No dependencies or services added. Six production app files including the project map; test files/fixtures are additional.
- Docker `test`, `lint` (govet/Staticcheck included), `build` passed. No new goroutines or concurrent code changes; race was not required. A real Docker mount smoke check confirmed the non-root writable Java cache alongside a nested DB volume, using an explicit local Unix socket, empty Docker config, no network, and an automatically removed anonymous volume. The initial check using the default socket failed because `/var/run/docker.sock` is absent; the explicit local socket check passed.
- Digest fixtures are deterministic synthetic scanner reports, not live registry acceptance. They cover own-layer vulnerabilities, clean inventory, arm64, unavailable digest, stale/missing DB timestamps, incomplete identity/inventory, EOL, and CI/production digest/platform/SHA differences. The production cache-timestamp path and CLI validation/JSON failures are tested too.
- Contract and CI/SM-06c guidance: [image-digest-scanning](../../product/architecture/image-digest-scanning.md). No server access, deployment, secret reads or pushes performed. On closure, Docker lint passed again with 0 issues and the implementation was committed as `3552b37`.

## Related

[Индекс программы](../../backlog/todo/server-maintenance/README.md). Метка: `server-maintenance`.

[Short summary](../short/24-11-26-app-server-maintenance-image-digest-scanning.md)
