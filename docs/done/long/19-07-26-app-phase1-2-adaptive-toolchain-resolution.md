---
type: done_long
status: done
project: app
created: 2026-07-19
area:
  - architecture
  - configuration
  - compatibility
  - scanning
related_code:
  - app/internal/toolchain
  - app/internal/config
  - app/internal/configinit
  - app/internal/scanner
  - app/cmd/vuelta
related_docs:
  - docs/product/architecture/app-boundaries-and-trust-model.md
  - docs/backlog/todo/17-07-26-app-phase1-3-self-contained-package-scanner-images.md
source:
  kind: discussion
---

**Commits:**
- app `79e0c0a` — "feat: add adaptive scanner toolchains"

# On-the-fly toolchain resolution: дефолт — детекция, конфиг — исключение

**Status:** implemented, ready for completion
**Order:** фаза 1, шаг 2 — после `19-07-26-app-phase1-1-scan-failopen-audit`;
Dockerfile-вход берётся из `17-07-26-app-phase1-3-self-contained-package-scanner-images`
(идёт параллельно).
**Last checked:** 2026-07-19

Заменяет `17-07-26-app-toolchain-capability-profiles.md` (удалена):
fail-closed capability-резолвер с curated-каталогом противоречил принятой
модели границ (`docs/product/architecture/app-boundaries-and-trust-model.md`).

**Scope (фаза 1): только scan-путь.** Update-сторона (перерезолв профиля,
drift rejection) — фаза 2, вне этой задачи; здесь важно лишь, чтобы snapshot
записывал достаточно данных о профиле для будущей проверки.

## Goal

`vuelta scan -p project` работает с первого раза на обычном node/python
проекте без единого digest'а в конфиге. Профиль — это результат детекции,
кэшируемый локально; запись в `update.toolchain_profiles` — только явный
operator override для исключений.

## Context

Сегодня scan требует заранее прописанный профиль с exact image digest в
`config.yaml`, а несовпадение любого constraint даёт отказ. При этом
`internal/toolchain.Detect` уже умеет без исполнения кода проекта извлекать
`Constraints{Stack, PackageManager, Runtime, ...}` из `package.json`,
`pyproject.toml` и lock-файлов — не хватает только дефолтного резолва вместо
обязательного ручного каталога.

Асимметрия из architecture note: scan — fail-open (частичный результат +
warning), update — fail-closed (pinned профиль из snapshot, drift
отклоняется).

## Design

- **Вкомпилированная таблица дефолтов**: маленькая версионируемая вместе с
  бинарём таблица `Constraints → базовый образ + scanner Dockerfile`
  (официальные образы Node 20/22/24, поддерживаемые Python; шесть
  существующих `scanner-images/*.Dockerfile` как embedded-ресурсы).
- **Локальная on-demand сборка**: при первом использовании профиля vuelta
  собирает scanner-образ локально из embedded Dockerfile с build-args из
  детекции, объявляя это оператору. Пин — локальный image ID; кэш по
  content-hash (Dockerfile + build-args). Никаких push, registry credentials
  и released-образов.
- **Override, не пререквизит**: `update.toolchain_profiles` остаётся как
  явный override (полный профиль с digest'ом); при совпадении constraints
  override выигрывает у дефолта, с diagnostic в `config validate`.
- **Scan fail-open**: неизвестный стек / неподдерживаемый constraint /
  неудачная сборка образа → workspace помечается в результатах с actionable
  warning, остальные workspaces сканируются.
- **Snapshot как контракт для фазы 2**: snapshot записывает источник профиля
  (`default` | `override`), image ID и версии инструментов. Сама
  drift-проверка в `update` — фаза 2.

## Implementation Steps

1. Вынести шесть Dockerfile из `scanner-images/` в embedded-ресурсы бинаря
   вместе с таблицей `Constraints → Dockerfile + build-args + default base
   image`.
2. Реализовать локальный build-кэш: content-hash входов → image ID;
   пересборка только при изменении входов; сборка идёт через существующую
   `dockerexec`-границу.
3. Переключить резолвер: сначала operator override из config, затем
   дефолтная таблица; отсутствие override больше не ошибка.
4. Сделать scan-путь fail-open: детекция/резолв/сборка при неудаче дают
   per-workspace warning в summary и `--json`, не глобальный отказ.
5. Snapshot: записывать источник профиля (`default` | `override`), image ID
   и версии инструментов. (Drift rejection в `update` — фаза 2.)
6. Упростить `config init`: больше не записывать digests в конфиг; показать
   выбранные дефолтные профили. Обновить `config.example.yaml` — реальные
   digest'ы заменить закомментированным примером override-формата.
7. Обновить `config validate`, CLI help, `docs/runbook-local.md`; убрать из
   runbook ручной digest-workflow (`docker manifest inspect`).

## Definition Of Done

- [x] Свежий конфиг без `update.toolchain_profiles`: scan обычного
  node/npm и python/uv проекта проходит end-to-end, образ собирается и
  кэшируется автоматически.
- [x] Node 24 проект (`engines.node: 24.x`) получает Node 24 дефолт, а не
  глобальный Node 22 — без правки конфига.
- [x] Неподдерживаемый стек в одном workspace не мешает сканировать
  остальные; warning называет constraint и способ добавить override.
- [x] Override с тем же constraints выигрывает у дефолта и виден в
  `config validate`.
- [x] Snapshot содержит источник профиля, image ID и версии инструментов
  (данные для drift-проверки фазы 2).
- [x] В `config.example.yaml` и runbook нет обязательных ручных digest'ов.

## Implementation Notes

- Scanner Dockerfiles/helpers are embedded in the binary and selected from a
  versioned Node 20/22/24 and Python 3.11/3.12/3.13 default table.
- Docker-local builds use a content-derived cache tag and snapshots persist
  format 6 toolchain source, image identity, and exact runtime/tool versions.
- Deterministic Docker verification passed: full tests, race tests, lint, and
  build. The phase-1 real-engine matrix remains the separate phase1-9 gate.

## Regression Tests

- Matrix: Node 20/22/24 × npm/pnpm, поддерживаемые Python × poetry/uv —
  резолв дефолта без конфига.
- Кэш: повторный scan не пересобирает образ; изменение build-args
  пересобирает.
- Fail-open: сломанный Dockerfile/недоступный Docker при сборке → warning и
  частичный результат, exit code scan отражает partial, не generic failure.
- Snapshot: записанные источник/image ID/версии соответствуют реально
  использованному профилю. (Drift-rejection тесты — фаза 2.)

## Related

- Границы и модель угроз:
  `docs/product/architecture/app-boundaries-and-trust-model.md`
- Dockerfile сканеров (сужена до локальной сборки):
  `17-07-26-app-phase1-3-self-contained-package-scanner-images.md`

[Short summary](../short/19-07-26-app-phase1-2-adaptive-toolchain-resolution.md)
