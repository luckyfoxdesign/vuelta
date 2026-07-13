**Commits:**
- app `e7b6f9f` — "feat: bootstrap vuelta app"

---
type: task
status: done
project: app
created: 2026-07-13
area:
  - bootstrap
  - build
  - ops
  - docs
related_docs:
  - docs/backlog/todo/13-07-26-app-init-a-core.md
  - docs/backlog/todo/13-07-26-app-init-e-acceptance.md
  - docs/backlog/todo/13-07-26-app-init-f-runner-isolation.md
  - docs/backlog/todo/13-07-26-app-init-h-test-fixtures.md
  - docs/folder-rules.md
  - docs/runbook-local.md
---

# ТЗ: vuelta — часть I. Локальный bootstrap, сборка и runbook

Часть общего ТЗ на `vuelta` (см. [[Related]]). Части A–H описывают инструмент и его тесты, но «шаг ноль» — как поднять репозиторий и реально запустить проверку локально — нигде не зафиксирован. Эта часть закрывает предпосылки локального запуска: скелет репозитория, сборка, реальные digest'ы в примере конфига, локальная egress-policy и переписанный `runbook-local.md`.

## 1. Скелет репозитория `app/`

`app/` создан из `_templates/sub-repo/` по `docs/folder-rules.md`:

- `app/AGENTS.md`, `app/CLAUDE.md`, `app/PROJECT_MAP.md`, `app/scripts/update-project-map.sh`.
- Go-структура `cmd/vuelta`, `internal/...`, `config.example.yaml`, `README.md`.
- `deploy/` с примерами launchd и systemd.
- `app/` — отдельный Git-репозиторий, игнорируемый workspace-репозиторием.

## 2. Сборка и Makefile

`Makefile` содержит Docker-цели `build-mac` (`darwin/arm64`), `build-linux`
(`linux/amd64`), общую `build`, а также `test` и `lint`. Критерий приёмки #5
закрывается одной командой `make build`.

## 3. Реальные digest'ы в `config.example.yaml`

Для `python:3.12-slim`, `ghcr.io/astral-sh/uv`, `node:22` и Bun закреплены
конкретные SHA-256 digest'ы; версии Poetry, pip-tools и npm-check-updates
указаны явно. Runbook описывает контролируемую процедуру обновления через
`docker manifest inspect --verbose`.

## 4. Локальная egress-policy

Update-контейнеры используют только внутреннюю сеть `vuelta-update-egress` и
локальный HTTP(S)-proxy с registry allowlist. Перед запуском updater проверяет
наличие сети и запущенное состояние proxy; при сбое возвращается понятная
fail-closed ошибка. Облегчённого режима или fallback на Docker bridge нет.

## 5. Local runbook

`docs/runbook-local.md` описывает предпосылки хоста, настройку config с
правами `0600`, optional GitHub token и fixtures/mocks, запуск proxy,
`config validate`, dry-run, project run, scan и доказательства для критериев
приёмки #1–#14. В нём явно отмечено, что workspace не деплоится, а routing/TLS
остаются во внешнем `dev/traefik-apps`.

## Verification

- `docker compose run --rm test`
- `docker compose run --rm race`
- `docker compose run --rm lint`
- `make build`
- `docker compose config --quiet`
- `vuelta config validate config.example.yaml` в Docker
- proxy smoke-test из internal-сети через allowlisted npm registry

## Definition Of Done

- [x] `app/` создан как отдельный Git-репозиторий и содержит bootstrap-структуру.
- [x] `make build` кросс-собирает `darwin/arm64` и `linux/amd64` одной командой.
- [x] `config.example.yaml` содержит реальные закреплённые digest'ы/версии и проходит `vuelta config validate`.
- [x] Локальная egress-policy работает fail-closed; обходного режима нет.
- [x] `docs/runbook-local.md` описывает воспроизводимую локальную проверку и acceptance fixtures.

## Related

- Part A: `docs/backlog/todo/13-07-26-app-init-a-core.md`
- Part E: `docs/backlog/todo/13-07-26-app-init-e-acceptance.md`
- Part F: `docs/backlog/todo/13-07-26-app-init-f-runner-isolation.md`
- Part H: `docs/backlog/todo/13-07-26-app-init-h-test-fixtures.md`
- Docs rules: `docs/folder-rules.md`
- Local runbook: `docs/runbook-local.md`

[Short summary](../short/13-07-26-app-init-i-local-bootstrap.md)
