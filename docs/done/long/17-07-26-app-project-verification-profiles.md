---
type: done_long
status: done
project: app
created: 2026-07-17
area:
  - configuration
  - testing
  - onboarding
  - safety
related_code:
  - app/internal/config
  - app/internal/configinit
  - app/internal/testrunner
  - app/internal/pipeline
  - app/cmd/vuelta
related_docs:
  - docs/runbook-local.md
source:
  kind: observation
---

**Commits:**
- app `8269449` — "feat: add explicit project verification profiles"

# Add explicit project verification profiles

**Status:** done
**Last checked:** 2026-07-17

## Goal

Не принимать произвольный Compose service за test service. Разрешить проектам с
разными test/build factories явно описывать bounded verification command, а
проектам без проверки — выполнять read-only scan без права update.

## Context

`project add` для `donutsvg` принял единственный Compose service
`s_svelteapp`, хотя его default command — `npm i && npm run dev`. Это dev server,
который изменяет bind-mounted workspace и не завершается как тест. В
`package.json` проекта отсутствуют `test`, `lint` и `check`; есть только
`build`. Текущая конфигурация формально валидна, но `update --dry-run` получил бы
неподходящий verification gate.

Разные проекты проверяются по-разному: test, lint, typecheck, build, несколько
команд или отдельный Compose profile. Vuelta должна моделировать это явно, без
shell command и эвристики «единственный service значит test».

## Implementation Steps

1. Ввести versioned verification profile: Compose file/service, explicit argv
   command override, per-step timeout, required steps и success exit semantics.
   Shell strings и inherited service command не используются неявно.
2. `project add` детектирует только декларативные candidates из allowlisted
   Compose/package metadata и показывает их пользователю. Dev/preview/watch
   commands не предлагаются как test gate.
3. Если надёжная verification команда не определена, разрешить workspace в
   `scan_only` state. Любой update/dry-run/apply fail closed до sandbox mutation
   с инструкцией настроить verification profile.
4. Поддержать common factories без привязки к одному ecosystem: test, lint,
   typecheck и build steps через approved container service и argv.
5. Перед сохранением config проверять, что service существует, command не
   пустой/interactive/watch, timeout положительный, а Compose policy разрешает
   selected service. Не выполнять project code во время wizard detection.
6. Test runner всегда применяет explicit command/timeout и гарантирует
   cancellation/cleanup; default long-running service command не запускается.
7. Показывать verification plan в `config validate`, scan summary и перед
   update confirmation; включать profile identity в snapshot.

## Definition Of Done

- [x] Единственный dev server больше не выбирается автоматически как test
  service.
- [x] Workspace без test scripts может безопасно сканироваться, но update и
  `update --dry-run` запрещены до настройки verification profile.
- [x] Verification поддерживает несколько explicit containerized steps и
  разные project factories без shell execution.
- [x] Каждый step имеет bounded timeout, output limit, cancellation и cleanup.
- [x] Snapshot связывает update с неизменным verification profile.
- [x] Wizard и config validation объясняют, почему project scan-only или ready
  for update.

## Regression Tests

- Compose service с `npm i && npm run dev`, watch/preview server и interactive
  command не принимаются как test gate.
- Explicit `npm test`, `npm run check`, build-only и multi-step profiles.
- Missing/renamed service, command drift и timeout invalidируют config/snapshot
  до update mutation.

## Verification

- `docker compose run --rm test`
- `docker compose run --rm race`
- `docker compose run --rm lint`
- `config.example.yaml` validated through a protected `0600` copy.
- `git diff --check`

## Related

- Local onboarding: `docs/runbook-local.md`

[Short summary](../short/17-07-26-app-project-verification-profiles.md)
