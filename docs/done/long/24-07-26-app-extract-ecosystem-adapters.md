---
type: done_long
status: done
project: app
created: 2026-07-24
area:
  - architecture
  - scanning
  - updates
  - extensibility
  - security
related_code:
  - app/internal/config/config.go
  - app/internal/configinit/init.go
  - app/internal/scanner/scanner.go
  - app/internal/scaninput/contract.go
  - app/internal/toolchain
  - app/internal/updater
  - app/cmd/vuelta/scan.go
  - app/cmd/vuelta/update.go
  - app/scanner-images
  - app/acceptance
related_docs:
  - docs/product/architecture/app-boundaries-and-trust-model.md
  - docs/done/long/13-07-26-app-init-a-core.md
  - docs/done/long/17-07-26-app-phase1-3-self-contained-package-scanner-images.md
  - docs/done/long/17-07-26-app-real-engine-scan-acceptance-matrix.md
source:
  kind: discussion
---

**Commits:**
- app `a8a1ceb` — "feat: extract ecosystem adapters and add deterministic stack resolution"

# Extract Built-In Ecosystem Adapters

**Status:** done

## Goal

Создать единую расширяемую инфраструктуру встроенных ecosystem adapters и
перенести в неё текущую специфику Python/Node package managers. После
рефакторинга добавление нового поддерживаемого ecosystem/package-manager pair
должно выполняться через новый адаптер и его scanner/fixtures/tests, без
размножения `switch` и таблиц по core-пакетам Vuelta.

Единицей расширения является не язык целиком, а пара
`stack/package_manager`: например, `python/poetry`, `python/uv`, `node/npm`,
`node/pnpm`, в будущем — `go/modules`, `rust/cargo` или `php/composer`.
Адаптеры одного языка могут переиспользовать общие parser/runtime helpers.

## Context

Сейчас знание об одном package manager распределено между несколькими
независимыми подсистемами:

- `internal/config` хранит allowlist stack/package-manager pairs;
- `internal/configinit` отдельно обнаруживает manifest и lock files;
- `internal/scanner` повторно задаёт обязательные файлы;
- `internal/scaninput` задаёт scanner input contracts и manager configs;
- `internal/toolchain` определяет runtime, manager version, lock format,
  scanner image и embedded defaults;
- `internal/updater/snapshot.go` выбирает scanner argv и парсит результаты;
- `internal/updater` отдельно выбирает update implementation;
- CLI повторно вычисляет разрешённые изменяемые файлы и содержит частные
  Python/Node ветвления.

Из-за этого добавление ecosystem требует согласованных правок во многих местах,
а пропущенная таблица или ветка может создать несовпадение между detection,
scan, snapshot, update и change allowlist.

Текущие security boundaries при этом должны остаться централизованными.
Адаптер не получает произвольный доступ к host, Docker socket, Git,
credentials или исходному worktree и не может ослабить container hardening,
egress policy, snapshot integrity, output/resource limits либо changed-path
validation.

## Architecture Target

1. `internal/ecosystem` содержит стабильные core-типы и маленькие capability
   interfaces, но не импортирует конкретные реализации:
   - identity/key и metadata;
   - project detection и manifest/lock constraints;
   - scan input contract;
   - toolchain/default profile specification;
   - candidate scanner specification и structured result decoder;
   - optional update factory;
   - allowed-change policy.
2. Конкретные встроенные реализации находятся под `internal/ecosystems/`.
   Допускается группировка common helpers по языку, но самостоятельная
   регистрация и acceptance contract задаются для каждой пары
   `stack/package_manager`.
3. `internal/ecosystems/catalog` явно и детерминированно собирает built-in
   adapters. Global `init()` registration, filesystem discovery и
   nondeterministic plugin loading не используются.
4. Core orchestration принимает только нормализованные типы: constraints,
   `scaninput.Contract`, toolchain specification, scanner argv/spec,
   `updatesnapshot.Candidate`, updater и change policy.
5. Возможности моделируются маленькими interfaces. Scan-only ecosystem не
   обязан реализовывать mutation; отсутствие updater capability должно
   приводить к явному scan-only/fail-closed поведению.
6. Security-sensitive execution остаётся в core:
   `scancontainer`/container runner, egress proxy, resource/output bounds,
   archive construction, snapshot binding, sandbox, Git и final diff
   validation. Адаптер возвращает данные и заранее проверенные argv, но не
   выполняет shell commands и не создаёт собственный execution boundary.
7. Public configuration сохраняет совместимость: существующие
   `stack`, `package_manager`, toolchain profiles и snapshot identities
   продолжают читаться и проверяться без автоматического rewrite.

## Out Of Scope

- Runtime-загрузка сторонних Go plugins, shared libraries или произвольных
  executables.
- Установка адаптеров из registry либо project-controlled directory.
- Разрешение project config задавать scanner commands, images, environment,
  registry endpoints или shell fragments.
- Добавление нового языка/package manager в рамках этой задачи: готовность
  инфраструктуры доказывается test-only reference adapter и migration текущих
  реализаций.
- Ослабление текущих scan/update security gates ради универсального API.

Внешние расширения, если они понадобятся, требуют отдельной задачи с
versioned protocol, signing/provenance, capability negotiation, isolation и
явной trust policy.

## Implementation Steps

1. Составить полную матрицу текущих ecosystem-specific решений для
   `python/{poetry,uv,pip-tools,requirements}` и
   `node/{npm,pnpm,bun}`: detection, required/optional inputs, manager config,
   runtime/version parsing, lock formats, scanner identity/argv/output,
   release-age support, update behavior, changed files и scan-only status.
2. Зафиксировать architecture decision для adapter boundary, dependency
   direction и ownership security invariants. Не создавать один большой
   interface: разделить detection, scan, toolchain, update и mutation policy
   capabilities.
3. Добавить `internal/ecosystem` с immutable descriptor/key, capability
   interfaces и typed errors. Registry должен отклонять duplicate/invalid
   keys, возвращать стабильный порядок и различать unsupported ecosystem,
   scan-only ecosystem и отсутствующую capability.
4. Добавить explicit built-in catalog под `internal/ecosystems/`. Catalog
   создаётся через обычный constructor и dependency injection; запретить
   package-level mutable registry и side-effect registration через `init()`.
5. Сначала перенести декларативные данные: supported pairs, required and
   optional files, manager configs, lock files/formats, scanner identity,
   capabilities и allowed changed files. Удалить дублирующие maps из config,
   scanner, scaninput и CLI.
6. Перенести root-only detection и constraints parsing в адаптеры, сохранив
   file size/type/symlink checks и запрет обхода parent directories. Общие
   безопасные readers/parsers оставить в core либо shared language helpers.
7. Перенести embedded toolchain defaults и scanner specifications. Конкретный
   адаптер описывает exact tools, Dockerfile/build args, supported runtimes,
   lock formats, capabilities, argv и decoder; build, image validation,
   container execution и egress остаются в `internal/toolchain`/core.
8. Перенести candidate scanner selection/decoding и updater construction за
   capability boundary. Сохранить нормализованный snapshot candidate contract,
   exact-version validation, release-age semantics и Docker image scanner
   composition.
9. Перевести config validation, onboarding, registered/adhoc scan, snapshot и
   update flows на один catalog. Удалить оставшиеся ecosystem-specific
   `switch`/maps из core, кроме явно обоснованной cross-ecosystem orchestration.
10. Добавить contract-test suite, запускаемую для каждого adapter, и
    test-only reference adapter, доказывающий подключение новой пары без
    изменения production core. Перенести текущие unit/fixture/real-engine
    acceptance cases на общий harness.
11. Обновить `app/PROJECT_MAP.md`, scanner image documentation, local runbook и
    architecture docs: структура адаптера, обязательные тесты, процедура
    добавления ecosystem и границы того, что адаптеру запрещено контролировать.

## Definition Of Done

- [x] Все текущие Python/Node package-manager implementations доступны через
  один explicit built-in catalog и сохраняют прежнее поведение.
- [x] В core нет отдельных дублирующих таблиц supported pairs, manifests,
  locks, manager configs, scanner commands и intended changed files.
- [x] Новый adapter можно добавить одной реализацией, одной записью explicit
  catalog, scanner build inputs при необходимости, fixtures и tests — без
  правок в config/scanner/toolchain/updater/CLI orchestration.
- [x] Scan-only adapters моделируются capability contract, а не специальными
  manager-name checks в CLI.
- [x] Registry детерминирован, immutable после construction, отклоняет
  duplicate/invalid keys и не использует `init()` side effects.
- [x] Adapter API не позволяет выразить shell command, inherited environment,
  host executable, host mount, Docker socket, arbitrary registry endpoint или
  отключение security policy.
- [x] Scanner execution остаётся container-only с текущими read-only root,
  non-root user, no-new-privileges, dropped capabilities, resource/output
  limits, minimal input archive и fail-closed egress.
- [x] Snapshot сохраняет достаточно adapter/toolchain identity, чтобы update
  не мог незаметно переключить реализацию между scan и mutation.
- [x] Existing config и snapshot compatibility либо сохранена, либо изменение
  schema/version явно спроектировано, протестировано и документировано без
  неявной миграции.
- [x] Процедура добавления нового ecosystem описана и включает security review,
  fixtures, contract tests и real-engine acceptance для scanner/update argv.
- [x] `docker compose run --rm test`, `race` и `lint` проходят.

## Regression Tests

- Table/contract tests проходят для каждого текущего adapter и проверяют
  detection, exact input contract, constraints, lock format, toolchain
  capability, scanner spec/decoder, mutation policy и updater availability.
- Duplicate key, empty/invalid key и nondeterministic catalog construction
  отклоняются до scan/config processing.
- Test-only `example/manager` adapter проходит detection → scan specification →
  normalized candidates → optional updater resolution без изменений core
  switch/maps.
- Scan-only adapter создаёт read-only result, но не update snapshot; попытка
  mutation завершается typed fail-closed error до запуска container.
- Malformed/oversized/symlink manifests по-прежнему отклоняются, adapters не
  читают parent directories, `.env`, manager config без opt-in или файлы вне
  своего exact contract.
- Hostile scanner output, unknown fields/versions, oversized JSON и non-exact
  candidate versions отклоняются существующими bounds/validation.
- Snapshot созданный одним adapter ID/version нельзя применить через другой
  adapter либо изменённый capability/toolchain contract.
- Existing npm, pnpm, Poetry, uv, pip-tools и requirements fixtures сохраняют
  ожидаемые scan/update/scan-only результаты.
- Real-engine matrix подтверждает неизменные image, argv, non-root,
  read-only/noexec, proxy/egress и output semantics для migrated adapters.

## Migration Safety

- Выполнять migration вертикальными срезами: сначала catalog и declarative
  descriptors, затем detection/input contracts, toolchain/scanner, updater и
  CLI. На каждом шаге один источник данных должен быть canonical; не оставлять
  две изменяемые production registry таблицы.
- Не переносить hardened runners в adapter packages и не давать adapters
  прямой `dockerexec`/Engine access. Dependency direction должна позволять core
  валидировать adapter output до любого privileged operation.
- Не заменять typed argv произвольной строкой или template language.
- Bun сохраняет текущий unsupported package-scanning contract до отдельного
  решения; сам рефакторинг не должен случайно объявить capability доступной.
- `python/requirements` сохраняет manager-independent vulnerability scanning и
  scan-only mutation semantics.

## Traceability

`24-07-26-app-extract-ecosystem-adapters` → one built-in ecosystem catalog →
current Python/Node managers migrated → new ecosystem added through bounded
capabilities without core branching.

## Completion Notes

- Added stable capability contracts under `internal/ecosystem` and concrete
  built-in adapters under `internal/ecosystems`.
- Migrated all seven existing Python/Node package-manager pairs to one explicit
  deterministic catalog, including typed scan-only behavior.
- Kept container execution, egress, sandboxing, Git, snapshot integrity, and
  changed-path validation in core-owned security boundaries.
- Bound new snapshots to adapter identity and version while retaining the
  documented compatibility path for existing format-7 snapshots.
- Added shared catalog contracts, a test-only reference adapter, decoder and
  acceptance coverage, and architecture/runbook documentation.
- Reverified on 2026-07-29 with `docker compose run --rm test`, `race`, and
  `lint`; all passed.

---
[Short summary](../short/24-07-26-app-extract-ecosystem-adapters.md)
