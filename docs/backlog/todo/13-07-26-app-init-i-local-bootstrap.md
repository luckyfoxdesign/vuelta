---
type: task
status: todo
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

`app/` ещё не существует. Создать его из `_templates/sub-repo/` по `docs/folder-rules.md`:

- `app/AGENTS.md`, `app/CLAUDE.md`, `app/PROJECT_MAP.md`, `app/scripts/update-project-map.sh` (допустим stub с TODO, если генерация ещё не реализована).
- Go-структура из части A, раздел 4 (`cmd/vuelta`, `internal/...`), `config.example.yaml`, `README.md`.
- `deploy/` с примерами планировщика из части D (`com.vuelta.run.plist`, `vuelta.service` + `vuelta.timer`).
- `app/` — отдельный git-репозиторий, игнорируемый workspace-репозиторием (см. workspace `CLAUDE.md`).

## 2. Сборка и Makefile (критерий приёмки #5)

`Makefile` в `app/` с целями:

- `build-mac` → `GOOS=darwin GOARCH=arm64`;
- `build-linux` → `GOOS=linux GOARCH=amd64`;
- `build` → обе;
- `test`, `lint` — только через Docker (workspace-правило «Docker-only для работы с кодом»; git и кросс-сборка бинарника — исключения, как определено в workspace-документах).

Критерий #5 (кросс-сборка одной командой) закрывается здесь; ни одна из частей A–G им не владела.

## 3. Реальные digest'ы в `config.example.yaml`

В части A `config.example.yaml` пиннит образы плейсхолдерами `<digest>`/`<exact-version>`, но preflight блокирует `latest` и образы без digest. Для реального локального прогона:

- Зафиксировать конкретные `sha256:`-digest'ы для `python:3.12-slim`, `ghcr.io/astral-sh/uv`, `node:22` и точные версии `poetry`/`pip-tools`/`npm-check-updates`.
- Digest'ы получаются с хоста через `docker manifest inspect`/`crane` (чтение метаданных registry, чужой код не исполняется — допустимо частью A/F).
- Документировать процедуру обновления этих digest'ов (когда и как их поднимать вручную).

## 4. Локальная egress-policy (fail-closed, часть F шаг 3)

Part F требует доменный allowlist registry на update-фазе и **fail-closed**, если policy не применить. Нужен работающий локальный механизм, иначе локально не отработает даже happy-path:

- Спроектировать и реализовать локальную egress-policy: отдельная Docker-сеть update-контейнера + egress-proxy (например, allowlisting HTTP(S)-proxy) с allowlist package registries и mock-registry из части H.
- Явно определить поведение, когда proxy недоступен: update не стартует (соответствует части F), с понятной диагностикой.
- Если для локальной отладки нужен облегчённый режим — он допускается только как явный флаг/конфиг с громким предупреждением в логе и запретом в CI/приёмке; по умолчанию политика строгая.

## 5. Переписать `docs/runbook-local.md`

Сейчас это неизменённый шаблон. Заменить содержимым «как локально проверить vuelta»:

- Предпосылки хоста: `git`, `docker`/`docker compose`, `trivy` и/или `osv-scanner`, `crane`, версия Go для сборки.
- `~/.config/vuelta/config.yaml` с правами `0600`, минимальный рабочий пример на базе fixtures части H.
- `GITHUB_TOKEN` (опционально; fine-grained `Dependabot alerts: read` для private), замоканный `claude_bin`, mock-registry/alerts/deploy-target из части H.
- Пошаговый чек-лист прогона приёмки #1–#14 локально: `vuelta config validate`, `vuelta run --dry-run`, `vuelta run --project ...`, `vuelta scan`.
- Явно: workspace-репозиторий не деплоится; production routing/TLS — внешний `dev/traefik-apps`.

## Definition Of Done

- [ ] `app/` создан из шаблона, проходит `validate-docs-frontmatter`/context-budget проверки workspace, игнорируется workspace-репозиторием.
- [ ] `make build` кросс-собирает `darwin/arm64` и `linux/amd64` одной командой (критерий #5).
- [ ] `config.example.yaml` содержит реальные закреплённые digest'ы/версии и проходит `vuelta config validate` без ручной доправки.
- [ ] Локальная egress-policy работает и fail-closed при недоступном proxy; облегчённый режим (если есть) запрещён в приёмке.
- [ ] `docs/runbook-local.md` переписан и по нему воспроизводимо проходятся сценарии приёмки #1–#14 на fixtures части H.

## Related

- Part A (структура репозитория, config, digest-пиннинг): `docs/backlog/todo/13-07-26-app-init-a-core.md`
- Part E (критерий приёмки #5 и запуск всей приёмки): `docs/backlog/todo/13-07-26-app-init-e-acceptance.md`
- Part F (egress-policy fail-closed, sandbox): `docs/backlog/todo/13-07-26-app-init-f-runner-isolation.md`
- Part H (fixtures и моки для локального прогона): `docs/backlog/todo/13-07-26-app-init-h-test-fixtures.md`
- Docs rules: `docs/folder-rules.md`
- Local runbook: `docs/runbook-local.md`
