**Commits:**
- app `8ec3667` — "feat: containerize vulnerability scanner"

---
type: task
status: todo
project: app
created: 2026-07-14
area:
  - security
  - vulnscan
  - docker
related_code:
  - app/internal/vulnscan/vulnscan.go
  - app/internal/config/config.go
  - app/config.example.yaml
  - app/internal/scanner/scanner.go
  - app/README.md
---

**Status:** todo, not started
**Last checked:** 2026-07-14

## Goal

`vulnscan.Scanner` не должен зависеть от бинарников `trivy`/`osv-scanner`, установленных на хост-машине пользователя. Сканер должен запускаться из pinned-digest Docker-образа, как остальные стадии pipeline (`updater`, `testrunner`), чтобы `vuelta scan`/`vuelta run` работали одинаково на любой машине, где есть только `git`+`docker`.

## Context

Обнаружено при попытке прогнать `vuelta scan` на реальных проектах (`dev/donutsvg`, `dev/memteg`) в тестовом режиме: ни `trivy`, ни `osv-scanner` не были установлены на хосте, и `vuelta scan` не может выполниться в принципе.

`internal/vulnscan/vulnscan.go:64-78` (`Scanner.command`) по умолчанию делает `exec.CommandContext(ctx, name, args...)` без `Dir`/сети/контейнера — то есть шеллится напрямую в PATH хоста. Это единственное место в pipeline, которое так делает: `updater` и `testrunner` всегда работают через `docker compose` с pinned-digest образами, non-root пользователем и явными лимитами (см. `../docs/done/short/...-f-runner-isolation.md`).

Усугубляющий момент: `vuln_scan.enabled: false` не пропускает security-gate, а фейлит его закрытым (`vulnscan.go:91-93`, `"local vulnerability scanner is disabled"`), то есть сканер сейчас обязателен для любого реального прогона `vuelta run`/`vuelta scan`, хотя `README.md` описывает `trivy`/`osv-scanner` как «optional».

`RequiredTools` в `internal/scanner/scanner.go:43` тоже не проверяет `trivy`/`osv-scanner` — отсутствие инструмента всплывает поздно, только внутри самого сканирования, с менее понятной ошибкой.

## Implementation Steps

1. Добавить в `config.VulnScanConfig` (и `ImageScanConfig`) pinned-digest образ сканера, по аналогии с `update.images` в `config.example.yaml` (например `vuln_scan.image: "aquasec/trivy@sha256:..."`).
2. Переписать `Scanner.command` (или добавить отдельный `dockerCommand`) так, чтобы `trivy fs`/`osv-scanner`/`trivy image` запускались через `docker run --rm` с этим pinned-образом: read-only bind-mount сканируемого каталога, non-root user, `cap_drop: [ALL]`, `no-new-privileges`, без сети кроме доступа к БД уязвимостей сканера (или volume с закешированной БД — уточнить, нужен ли сканеру egress и как это соотносится с `update.egress`-политикой).
3. Оставить `Command` injectable-поле как есть — тесты продолжают мокать без Docker.
4. Убрать/скорректировать зависимость от host PATH: `internal/scanner.RequiredTools` не должен требовать `trivy`/`osv-scanner` на хосте, если сканер теперь всегда контейнеризован (host-зависимость остаётся только `git`+`docker`, как в остальном pipeline).
5. Обновить `config.example.yaml`, `README.md` (раздел Stack/Runtime dependencies) и `app/PROJECT_MAP.md` (`internal/vulnscan/` в Notable Directories) под новую модель.
6. Решить и задокументировать вопрос свежести БД уязвимостей внутри контейнера (`database_max_age_hours` уже проверяется в коде) — образ обновляется пересборкой/перетэгиванием digest, БД тянется сканером сам изнутри контейнера, нужно явно описать, как это не расходится с egress-политикой `update.egress`.

## Definition Of Done

- [ ] `vuelta scan` и `vuelta run` проходят security-gate на машине без установленных `trivy`/`osv-scanner`, имея только `git`+`docker`.
- [ ] `Scanner.command` по умолчанию всегда идёт через `docker run` с pinned-digest образом; прямой вызов host-бинарника удалён из некэшированного (не-тестового) пути.
- [ ] Контейнер сканера соответствует той же security-схеме, что и `updater`/`testrunner` (non-root, `cap_drop: [ALL]`, `no-new-privileges`, явные лимиты, без host-mount за пределами read-only сканируемого каталога).
- [ ] `config.example.yaml`, `README.md`, `PROJECT_MAP.md` описывают контейнеризованный сканер и убирают трактовку `trivy`/`osv-scanner` как host-инструментов.
- [ ] Существующие unit-тесты `vulnscan_test.go` зелёные; добавлен(ы) тест(ы), покрывающий(е) сборку `docker run` аргументов для реального (не-мок) пути.
- [ ] `docker compose run --rm test` и `docker compose run --rm lint` в `app/` проходят.

## Related

- Architecture: `docs/product/architecture/<slug>.md` (если потребуется зафиксировать решение отдельно)
- Related tasks: `docs/done/long/13-07-26-app-init-f-runner-isolation.md` (модель изоляции, которую нужно распространить на сканер)

[Short summary](../short/14-07-26-app-vulnscan-containerize.md)
