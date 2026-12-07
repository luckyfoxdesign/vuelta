---
type: idea
status: draft
project: app
created: 2026-07-31
area:
  - automation
  - configuration
  - security
  - supply-chain
  - operator-experience
related_code:
  - app/cmd/vuelta/update.go
  - app/cmd/vuelta/project.go
  - app/internal/config
  - app/internal/configinit
related_docs:
  - app/config.example.yaml
  - docs/runbook-prod.md
  - docs/runbook-local.md
source:
  kind: discussion
---

# Auto-draft verification profiles for `update local` / `update`

**Status:** декомпозирована 2026-08-01 в четыре задачи, текст ниже сохранён как
история. Реализовывать по задачам, не по этому файлу:

Порядок реализации закодирован в номерах; 01 и 02 обязаны выехать парой,
03 и 04 — самостоятельные follow-up'ы:

1. `docs/backlog/todo/01-08-26-app-verify-profile-01-generate-hardened-compose.md`
2. `docs/backlog/todo/01-08-26-app-verify-profile-02-project-local-promotion.md`
3. `docs/backlog/todo/security/01-08-26-app-verify-profile-03-pin-script-body.md`
4. `docs/backlog/todo/01-08-26-app-verify-profile-04-image-digest-staleness.md`

**Что в тексте ниже оказалось неверным** (проверено по коду 2026-08-01):

- «Ни одна CLI-команда этого не генерирует» — неверно. `project add
  --verification NAME` уже собирает `verification.steps` со `state: ready` из
  `package.json` (`configinit/init.go:222`, `:473`) и уже требует подтверждения
  через diff и `--yes` (`cmd/vuelta/project.go:244`). Предложенные
  `project verify draft` / `approve` частично переизобретали существующее.
- Настоящий пробел уже: генератора `compose.verify.yml` нет, а кандидаты
  предлагаются только при наличии compose-сервиса `verify`/`verification`/`ci`
  (`init.go:292`).
- Раздел «Key tradeoff / risk» преувеличен. `testrunner.validateCompose`
  (`testrunner.go:239`) — строгий fail-closed allowlist, и Compose получает
  пересериализованную проверенную модель, а не YAML из репозитория. Генератор
  не может выдать больше прав, чем ручной файл. Тело скрипта к тому же
  перепроверяется при каждой загрузке конфига (`config.go:1002`), а не
  однократно при approve.
- Реальная незакрытая дыра в тексте не названа: тело скрипта не запинено, и
  подмена одной безопасной команды на другую проходит молча. Approve-гейт её
  не закрывает. Вынесено отдельной задачей.

**Принятые решения по Open Questions ниже:**

- `draft` как третье состояние — **отклонено**: цена (схема, миграция, все
  switch в `scan.go`, JSON-контракт, планировщик) не окупается, `scan_only`
  плюс сгенерированный файл уже выражают «подготовлено, но не одобрено».
- Неоднозначный скрипт — fail closed с подсказкой `--script NAME`.
- Автогенерация при `scan` — **нет**: ломает контракт «repository writes: none».
- Лимиты ресурсов — константы в одном месте, замена придёт из
  `28-07-26-app-adaptive-scanner-memory-budget.md`.
- Протухание digest — отдельной задачей, не блокирует генератор.
- Имя файла остаётся `compose.verify.yml`: оно уже в списке распознаваемых
  имён (`init.go:26-28`), а `vuelta.yml` путался бы с `.vuelta.yaml`.

## Context (as istorii vozniknoveniya)

Во время попытки локально прогнать весь update-контур Vuelta на реальных
проектах из `dev/` (не в `app/`) выяснилось: `scan` онбордит любой новый
проект в `verification.state: scan_only` по умолчанию, и в этом состоянии
`update` и `update --dry-run` жёстко отключены
(`update.go`: `"project %q is scan-only; update and update --dry-run are
disabled"`).

Единственный документированный путь в `state: ready` — вручную написать
`compose.verify.yml` (hardened non-root контейнер, `read_only`,
`cap_drop: ALL`, pinned digest базового образа) и явные `verification.steps`
в `.vuelta.yaml` с argv команды. `config.example.yaml` прямо говорит, что это
осознанно: *"A ready multi-step profile uses explicit argv and never
inherits a service command"*.

На практике при прогоне на `dev/iholpro` это означало вручную: определить
build-скрипт из `package.json`, вручную `docker pull node:22-bookworm-slim`
чтобы получить реальный digest (не гадать), вручную собрать
`compose.verify.yml` по образцу из другого проекта (`dev/donutsvg`), вручную
дописать `verification.steps` в `.vuelta.yaml`. Ни одна CLI-команда
(`project list`, `project add`, `config init`) этого не генерирует — только
статические подкоманды `scan`/`update`/`deploy`/`project`/`config`/
`environment`/`commands`.

## Problem

Это нормально для одного проекта под ревью, но не масштабируется на
оператора, у которого таких проектов десятки (в `dev/` их около десятка
только с `package.json`+`package-lock.json`), и тем более не масштабируется
на сервер: там нет времени и часто интерактивного редактора, чтобы вручную
собирать профиль под каждый проект. Без автоматизации `update`/`update local`
реалистично останется недоступен почти для всех managed-проектов, кроме
горстки вручную настроенных — то есть resource-conscious update workflow
(`docs/done/short/30-07-26-app-resource-conscious-update-workflow.md`)
работает только в теории, если создание профиля остаётся полностью ручным.

## What the operator wants

- Не тратить время на ручной сбор `compose.verify.yml` и digest'ов для
  каждого проекта.
- При этом не терять возможность написать профиль руками для нестандартных
  случаев (нет `package.json`/`pyproject.toml` build-скрипта, кастомный
  multi-step пайплайн, monorepo и т.п.) — автоматизация должна быть путём
  по умолчанию, а не единственным.

## Recommendation (my take)

Добавить **предложение** черновика, а не автоматическое включение:

- Новая явная подкоманда, например `vuelta project verify draft [--directory
  PATH]`: статически детектит `build`/`test` скрипт из
  `package.json`/`pyproject.toml`, резолвит и пинит digest базового образа
  через реальный `docker pull`/inspect (не угадывает), генерирует
  `compose.verify.yml` по уже существующему hardened-шаблону (non-root,
  `read_only`, `cap_drop: ALL`, `no-new-privileges`, tmpfs `/tmp`,
  internal-only network) и пишет `verification.state: draft` — новое
  промежуточное состояние, отдельное от `scan_only` и `ready`.
- `draft` состояние **не разблокирует** `update`/`update local` — точно так
  же fail-closed, как `scan_only` сегодня.
- Отдельная явная команда `vuelta project verify approve [--directory PATH]`
  печатает предложенный профиль (diff/полный вывод, по образцу
  `catalog sync`-диффа из `app-remote-profile-catalog.md`) и только после
  явного `--yes`/подтверждения переводит `draft` → `ready`.
- Генератор никогда не исполняет ничего внутри draft-фазы — только
  статический разбор манифеста и метаданные образа. Ни один сгенерированный
  скрипт не запускается до отдельного человеческого approve.

## Key tradeoff / risk

Основной риск — ровно тот, от которого защищается текущий ручной дизайн:
`compose.verify.yml`/`verification.steps` описывают, какая команда
выполняется в контейнере с доступом к репозиторию. Если сгенерировать это
автоматически из `package.json` **и** сразу включить `ready`, компрометация
`package.json` (supply-chain атака на зависимость или сам скрипт) превращается
в тихий RCE-путь без оператора в цикле — именно то, что комментарий в
`config.example.yaml` явно исключает ("never inherits a service command").

Поэтому автогенерация обязана оставаться в два шага (draft → explicit
approve), а не схлопываться в одну команду. Ручное написание профиля должно
остаться доступным как override — так же, как `update.toolchain_profiles`
уже сегодня побеждает embedded-дефолт (`config.example.yaml`, комментарий
"A compatible override wins over the embedded default").

## Open questions (resolve before implementing)

- Что делать, если `package.json` не содержит однозначного build/test
  скрипта (несколько кандидатов, monorepo workspaces) — fail closed с
  понятной ошибкой, предлагающей `--script NAME`?
- Нужен ли `draft` как отдельное состояние в схеме `.vuelta.yaml`, или
  достаточно писать файл вне `.vuelta.yaml` (например,
  `.vuelta/verify.draft.yaml`) и не трогать `verification.state`, пока нет
  approve?
- Как это стыкуется с `vuelta-deploy-worker`/автоматикой на сервере: должен
  ли `draft` генерироваться автоматически при первом `scan`, или только по
  явному вызову оператора?

## Related

- Ручной паттерн ready-профиля, который это должно заменить:
  `app/config.example.yaml` (`workspaces[].verification.steps`).
- Похожий прецедент "предложить, но не включить самостоятельно" уже
  предлагался для профилей тулчейна: `app-remote-profile-catalog.md`
  (`catalog sync` печатает diff до сохранения).
