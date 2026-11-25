---
type: idea
status: draft
created: 2026-07-14
updated: 2026-07-15
area:
  - cli
  - ux
  - app
related_code:
  - app/cmd/vuelta/main.go
  - app/internal/configinit
  - app/internal/updatesnapshot
  - app/internal/localupdate
related_docs:
  - app/README.md
---

# vuelta CLI — явный двухшаговый workflow

## Цель

`vuelta` должна быть понятна по первому экрану и безопасна без знания
внутреннего устройства приложения.

Основной workflow намеренно состоит из двух команд:

```text
scan → review → update SNAPSHOT_ID
```

`scan` ничего не изменяет и создаёт проверяемый snapshot. `update` применяет
только этот snapshot после повторной валидации и явного подтверждения.

Однокомандного `scan + update` нет. Команда `run` удаляется. Это продуктовый
инвариант, а не временное ограничение реализации: между обнаружением
обновлений и изменением проекта всегда должна существовать явная точка
контроля. Автоматизация использует тот же двухшаговый flow через JSON.

## Принципы

- Безопасное поведение используется по умолчанию.
- Массовая область действия всегда задаётся явно через `--all`.
- `--yes` подтверждает показанный план, но не отключает security-гейты.
- Интерактивность, формат вывода и подтверждение — независимые понятия.
- Human-readable output можно менять; JSON и exit-коды являются публичным API.
- Ограничения парсера не должны становиться ограничениями пользователя.
- Ошибка объясняет, что произошло, почему и что делать дальше.
- Все изменяющие операции показывают итоговый план и результат.

## Итоговое дерево команд

```text
vuelta [global options]
├── project
│   ├── list [--json]
│   └── add [options] [--yes] PATH
├── scan [-p NAME | -d PATH | --all] [options]
├── update [options] SNAPSHOT_ID
├── config
│   ├── init [--replace] [--yes]
│   └── validate [--json]
├── tasks
│   └── list [--json]
├── deploy                         # только в `vuelta help --all`
│   ├── enqueue
│   └── worker
└── help [command] [--all]
```

`deploy enqueue` и `deploy worker` остаются командами для CI/сервера. Их
синтаксис и security-инварианты этот редизайн не меняет.

## Глобальные опции

```text
-c, --config PATH   использовать другой config.yaml
    --no-input      запретить любые интерактивные вопросы
    --no-color      отключить цвет и terminal formatting
-h, --help          показать help
    --version       показать версию и завершиться
```

Глобальные опции работают для всех команд и могут стоять до или после
subcommand, если это не создаёт неоднозначности:

```text
vuelta --config ./vuelta.yaml scan
vuelta scan --config ./vuelta.yaml
```

Флаги команды разрешены как до, так и после позиционного аргумента:

```text
vuelta update --dry-run abc123
vuelta update abc123 --dry-run
vuelta project add --name api ./api
vuelta project add ./api --name api
```

`--` завершает разбор флагов. Для этого нужен общий CLI-parser или небольшой
общий слой над stdlib `flag`; требование stdlib ставить positional последним
в пользовательский контракт не переносится.

## Выбор цели

`scan` использует одно из четырёх взаимоисключающих правил:

1. Без target — зарегистрированный проект, содержащий текущую директорию.
2. `-p NAME`, `--project NAME` — зарегистрированный проект по устойчивому
   уникальному имени.
3. `-d PATH`, `--directory PATH` — указанная директория; если она не
   зарегистрирована, это явный adhoc-scan без изменения конфигурации.
4. `--all` — все зарегистрированные проекты.

Если текущая директория не относится к зарегистрированному проекту, `scan`
не выбирает все проекты и не добавляет текущую директорию автоматически. Он
завершается с подсказками:

```text
vuelta scan --directory .
vuelta project add .
vuelta scan --all
```

Для сопоставления используются canonical paths. При вложенных workspace
побеждает наиболее длинный совпавший путь. Неоднозначность считается ошибкой
конфигурации.

Изменяющей команды «обновить все проекты» нет. `update` принимает ровно один
`SNAPSHOT_ID`.

## `project`

### `project list`

Показывает устойчивое имя и canonical path каждого проекта. При
`--json` использует общий JSON-контракт.

### `project add [options] PATH`

Добавляет проект в существующий config:

```text
vuelta project add ./api --name api-service
```

Опции проекта включают существующие параметры `--stack`,
`--package-manager`, `--branch`, `--remote`, `--allow-path`, `--docker-file`,
`--runtime-image` и остальные поля workspace-конфигурации.

Правила:

- `name` хранится в конфигурации явно и не вычисляется из basename после
  добавления.
- Имена уникальны в пределах config.
- Один canonical path не может принадлежать двум проектам.
- Повторный вызов с тем же именем, путём и настройками идемпотентен.
- Конфликт имени, пути или настроек завершается ошибкой и ничего не пишет.
- В интерактивном терминале отсутствующие обязательные значения можно
  запросить.
- При `--no-input` отсутствующие значения приводят к ошибке с названием
  нужного флага.
- Перед записью показывается diff; запись требует подтверждения или `--yes`.

Существующие конфиги без `name` продолжают загружаться с временным fallback
на `filepath.Base(path)` и предупреждением. `project add` для уже известного
пути с явным `--name` может заполнить отсутствующее имя после показа diff.

Конфигурация редактируется через `yaml.Node`: пользовательские комментарии и
порядок ключей сохраняются. Запись атомарная: temp-файл в той же директории,
перенос допустимых прав, затем rename. Symlink и права шире `0600` приводят к
отказу.

## `config`

### `config init`

Создаёт пустой config по системному пользовательскому пути либо по
`--config PATH`. Добавление проекта выполняется отдельной командой
`project add`.

Если файл уже существует, команда ничего не меняет. Полная замена возможна
только через семантически явный `--replace`, после показа diff и
подтверждения. В non-interactive режиме для замены одновременно требуются
`--replace` и `--yes`.

`--force` не используется: он не должен скрыто менять операцию «создать» на
«перезаписать весь config».

Это осознанная переработка wizard из app-коммита `8436ba9`. Реализованные там
детерминированное обнаружение stack/package manager, интерактивные prompts,
flag-based non-interactive ввод, path confinement и validation не удаляются:
они переиспользуются в `project add`. Из `config init` уходит только создание
первого workspace одновременно с самим config.

### `config validate`

Проверяет синтаксис, права, уникальность имён и путей, обязательные поля и
ссылки на локальные ресурсы. Ничего не исправляет автоматически. Поддерживает
`--json`.

## `scan`

```text
vuelta scan [-p NAME | -d PATH | --all]
            [--only vulnerabilities|packages]
            [--policy PATH]
            [--min-release-age DURATION]
            [--allow-project-config]
            [--execution container|local]
            [--fail-on vulnerabilities]
            [--json]
```

### Результат

`scan` является read-only операцией. Он выводит:

- найденные уязвимости;
- кандидатов на обновление зависимостей;
- использованные и пропущенные инструменты;
- предупреждения security-политики;
- отдельный snapshot для каждого проекта, где найдены кандидаты на update.

Если найдены кандидаты на обновление, human-readable output заканчивается
готовой командой:

```text
Next: vuelta update abc123
```

При альтернативном config:

```text
Next: vuelta update --config ./vuelta.yaml abc123
```

Для `--all` ошибка одного проекта не останавливает остальные. Успешные
результаты и snapshots сохраняются, ошибка прикрепляется к соответствующему
проекту, общий exit-код становится `1`.

### Выбор отчёта

- Без `--only` выполняются обе проверки.
- `--only vulnerabilities` не ищет package updates и не создаёт snapshot.
- `--only packages` не запускает CVE scanners и создаёт snapshot при наличии
  кандидатов.
- Одновременные `--skip-packages` и `--skip-vulnerabilities` удаляются как
  неоднозначная модель.

Находки уязвимостей сами по себе по умолчанию не являются ошибкой: scan
успешно ответил на вопрос и возвращает `0`. Для CI-gate используется
`--fail-on vulnerabilities`; при находках он возвращает `5`, сохраняя
полный отчёт.

Если отчёт об уязвимостях запрошен, но ни один CVE scanner не доступен,
команда завершается ошибкой. Тихий `0 findings` запрещён.

### Workspace и adhoc

Зарегистрированный проект всегда сканируется в контейнере. Local execution
для workspace запрещён.

Незарегистрированный `--directory PATH` является adhoc-scan:

- `--execution container` — дефолт, используется временный контейнер vuelta;
- `--execution local` — явное аудируемое разрешение использовать инструменты
  из системного `PATH`.

Автоматического fallback с container на local нет. Если Docker недоступен,
команда завершается с `exitEnv` и подсказывает явный
`--execution local`. Prompt для выбора execution mode не используется, поэтому
поведение одинаково в терминале, CI и pseudo-TTY.

В local mode vuelta использует package manager, `trivy` и `osv-scanner` из
`PATH`. Каждый отсутствующий инструмент явно отражается в отчёте.

### Policy и возраст релиза

`--policy PATH` необязателен. Без policy обновляться могут только зависимости,
уже присутствующие в manifest; policy может дополнительно сузить allowlist.

Минимальный возраст релиза действует и без policy. Дефолт — 7 дней.
`--min-release-age 0` является явным отключением этой защиты.

Если package manager не может подтвердить возраст кандидата, snapshot
помечает кандидата как unverified. `scan` не превращает отсутствие проверки
в разрешение на update.

## Snapshot-контракт

Новый контракт использует `updatesnapshot.FormatVersion = 2`. Повышение с
версии 1 обязательно, потому что `origin`, adhoc identity, scan-time флаги,
policy path/hash и unverified release-age markers изменяют обязательную
структуру и security-семантику snapshot.

Snapshots формата 1 намеренно не мигрируются. Они короткоживущие, поэтому
`update` отклоняет их с `exitSnapshot` и предлагает повторить `vuelta scan`.
Такое несовпадение является ожидаемой invalidation, а не internal error.

Только `scan` создаёт snapshot. Snapshot содержит:

- format version и ID;
- origin: `workspace` или `adhoc`;
- project name либо canonical adhoc path;
- хэши manifest и lock-файлов;
- найденные кандидаты и их точные версии;
- признак проверки release age для каждого кандидата;
- canonical policy path и hash либо явный sentinel отсутствующей policy;
- scan-time значения `--allow-project-config` и `--min-release-age`;
- hash эффективной policy.

Snapshot не содержит разрешения на apply-time ослабления. В частности,
`--allow-scripts` и `--allow-unverified-release-age` передаются только в
`update` и всегда показываются в плане.

Перед любыми environment checks и изменениями `update` проверяет:

- существование и срок жизни snapshot;
- format version;
- совпадение origin и target;
- текущие input hashes;
- существование, тип и hash policy;
- допустимость всех кандидатов.

Любое несовпадение приводит к `exitSnapshot`; ничего не изменяется.

## `update`

```text
vuelta update [--dry-run] [--yes] [--json]
              [--execution container|local]
              [--allow-scripts]
              [--allow-unverified-release-age]
              SNAPSHOT_ID
```

Команда принимает ровно один snapshot. Batch apply и неявного `--all` нет.

### План и подтверждение

После валидации snapshot, но до записи, `update` показывает:

- проект и origin;
- изменяемые файлы;
- пакеты и переходы версий;
- проверки и тесты;
- возможные commit и push;
- execution mode;
- эффективные security-гейты.

Любой обычный update, включая workspace update в песочнице, требует
подтверждения:

```text
Apply this update? [y/N]
```

Песочница защищает окружение выполнения, но не заменяет подтверждение
намерения изменить рабочую копию, создать commit или выполнить push.

В non-interactive режиме без `--yes` команда отказывается. `--yes`
подтверждает только показанный план и не меняет execution mode, snapshot,
policy или security-гейты.

### Workspace update

- Всегда требует Docker и использует настроенную песочницу.
- Применяет package update, выполняет проверки и настроенные тесты.
- При успехе изменяет рабочую копию и выполняет commit/push только согласно
  конфигурации проекта и показанному плану.
- `--execution local` запрещён.

### Adhoc update

- `--execution container` является дефолтом.
- `--execution local` является явным разрешением использовать локальный
  package manager.
- Project tests не запускаются: у незарегистрированной директории нет
  доверенного `TestProfile`.
- Writable surface на хосте ограничен manifest и lock-файлом.
- Update выполняется в private writable copy; после проверки consistency
  разрешённые файлы атомарно копируются обратно.
- Запись в другие host paths считается security error.

В отличие от неявного интерактивного fallback, явный `--execution local`
работает и в автоматизации. Для реальной записи там дополнительно требуется
`--yes`.

### Dry run

`--dry-run` не требует подтверждения плана и не создаёт долговечных изменений:

- workspace: update, проверки и тесты выполняются только в одноразовой
  песочнице; нет изменений рабочей копии, commit и push;
- adhoc: план проверяется в container или explicit local private copy;
  host manifest и lock не заменяются.

`--dry-run` не отключает environment и security checks.

## Security-гейты

| Гейт | Дефолт | Явное изменение |
|---|---|---|
| Lifecycle scripts | запрещены | `update --allow-scripts` |
| Project-local vuelta config | игнорируется | `scan --allow-project-config` |
| Минимальный возраст релиза | 7 дней | `scan --min-release-age DURATION`; `0` отключает |
| Неподтверждённый возраст кандидата | update запрещён | `update --allow-unverified-release-age` |
| Local tools вместо контейнера | запрещены | `--execution local`, только adhoc |
| Запись, commit и push | требуют подтверждения | `update --yes` |
| Массовый scan | не выбирается неявно | `scan --all` |

Security-флаги видны в shell history, CI log и service definition. Prompt не
используется как единственный способ ослабить security-инвариант.

## Интерактивность

- Prompt разрешён только при TTY на stdin и без `--no-input`.
- `--no-input` запрещает все prompts, но ничего не подтверждает.
- `--yes` подтверждает update или явно показанный config diff.
- `--json` меняет только формат вывода и не подтверждает действия.
- Отсутствующий обязательный ввод в non-interactive режиме приводит к ошибке
  с точным названием нужного флага.
- Ctrl-C немедленно сообщает об отмене, запускает ограниченный по времени
  cleanup и завершает процесс с `130`.

## JSON-контракт

Все команды с `--json` возвращают объект-envelope, никогда не top-level
array:

```json
{
  "format": 1,
  "command": "scan",
  "results": [],
  "summary": {},
  "warnings": [],
  "errors": []
}
```

Пример частичного результата `scan --all --json`:

```json
{
  "format": 1,
  "command": "scan",
  "results": [
    {
      "project": "api",
      "status": "ready",
      "snapshot_id": "abc123"
    },
    {
      "project": "web",
      "status": "failed",
      "error": {
        "code": "dirty_worktree",
        "message": "Working tree contains uncommitted changes",
        "hint": "Commit or stash the changes and run scan again"
      }
    }
  ],
  "summary": {
    "succeeded": 1,
    "failed": 1
  },
  "warnings": [],
  "errors": []
}
```

Правила:

- stdout содержит только один валидный JSON document.
- Progress, human diagnostics и debug logs не попадают в stdout.
- Ошибки имеют стабильный machine code, human message и optional hint.
- Partial failure кодируется внутри соответствующего result.
- Top-level ошибка до выбора проекта помещается в `errors`.
- Новые optional fields могут добавляться без увеличения `format`.
- Удаление поля, изменение типа или семантики требует нового `format`.
- Автоматизация читает `snapshot_id` только из JSON и никогда не парсит
  human-readable output.

## Exit-коды

| Код | Значение |
|---:|---|
| `0` | команда успешно выполнила запрошенную операцию |
| `1` | execution failure или partial failure |
| `2` | неверный вызов или config error |
| `3` | snapshot отсутствует, истёк или больше невалиден |
| `4` | окружение не готово (`exitEnv`) |
| `5` | findings при явно заданном `--fail-on vulnerabilities` |
| `130` | отменено через Ctrl-C |

При `--json` non-zero exit не отменяет JSON-контракт: stdout всё равно
содержит валидный envelope с результатами и ошибками.

### Приоритет exit-кодов для `scan`

Приоритет определяется типом результата, а не числовым значением кода:

1. Ошибка до начала обработки целей возвращает точный `exitConfig` или
   `exitEnv`.
2. После начала `scan --all` хотя бы один failed result возвращает
   `exitFailure`, даже если одновременно найдены уязвимости.
3. Если failed results нет, но `--fail-on vulnerabilities` совпал с
   findings, возвращается код `5`.
4. В остальных случаях возвращается `0`.

JSON при совмещении partial failure и findings содержит обе категории данных;
выбор итогового exit-кода не удаляет результаты.

## Human-readable output

Длительная команда показывает короткие стадии и финальную сводку. В TTY
допустимы цвет и обновляемый progress; при redirect, `--no-color`,
`NO_COLOR` или `TERM=dumb` terminal formatting отключается. В non-TTY нет
анимации и перезаписи строк.

Успешная изменяющая команда сообщает конечное состояние: изменённые файлы,
проверки, commit и push. Ошибка заканчивается actionable-подсказкой. Stack
trace и внутренние имена структур доступны только в debug output.

## Help

`vuelta` без аргументов показывает короткий каталог:

```text
vuelta — проверяет и безопасно обновляет зависимости

Основной workflow:
  scan                         найти уязвимости и обновления
  update SNAPSHOT_ID           применить проверенный snapshot

Проекты и состояние:
  project list                 показать проекты
  project add PATH             добавить проект
  config init | validate       создать или проверить config
  tasks list                   показать задачи на деплой

Начать с текущего проекта:
  vuelta scan

Подробности:
  vuelta help <command>
  vuelta help --all            также показать команды CI/сервера
```

`-h` и `--help` являются эквивалентами и показывают полный help для текущей
команды. Help начинается с типичных примеров, затем показывает usage, options,
defaults и security implications. Неизвестная команда предлагает ближайшее
известное имя, но ничего не запускает автоматически.

## Автоматизация без `run`

Планировщик или CI выполняет тот же workflow, что человек:

1. Запускает `vuelta scan --all --json`.
2. Читает `results[]` и выбирает элементы со `status: "ready"`.
3. Для каждого `snapshot_id` последовательно вызывает
   `vuelta update --yes --json SNAPSHOT_ID`.
4. Продолжает после ошибки отдельного проекта, если политика orchestration это
   разрешает.
5. Возвращает общий non-zero status, если scan или хотя бы один update
   завершился ошибкой.

Оркестрация нескольких snapshots остаётся вне CLI. Это сохраняет
одноцелевой контракт `update` и делает массовую запись видимой в service
script вместо скрытого поведения `vuelta run`.

Перед удалением старого `run` обязательно проверить и мигрировать:

- `deploy/vuelta.service`;
- `deploy/com.vuelta.run.plist`;
- `deploy/vuelta-deploy-worker.*`;
- остальные scripts и units с `vuelta run`, `--json-logs` и старыми
  `package ...` командами.

`--json-logs` не переносится автоматически. Если файловый лог всё ещё нужен
новой orchestration, его формат задаётся отдельно от stdout JSON и не должен
называться просто `--json`.

## Совместимость

Старые формы удаляются только после проверки и миграции локальных timers,
services и scripts:

- `run`;
- `package scan`;
- `package update`;
- `package local scan`;
- `package local update`;
- `--skip-packages`;
- `--skip-vulnerabilities`;
- `--json-logs`.

Внешних пользователей сейчас нет, поэтому deprecation aliases не обязательны.
Проверка реальных локальных consumers перед merge обязательна.

Конфигурация мигрируется лениво: отсутствие нового поля `name` не приводит к
автоматической перезаписи файла.

## Этапы реализации

### Фаза 1 — CLI-контракт и parser

- Общий command router и parser с interspersed flags.
- Глобальные `--config`, `--no-input`, `--no-color`, `--help`, `--version`.
- Новый help-каталог и command-specific help.
- Golden tests для help, usage, ошибок и порядка аргументов.
- `internal/*` не менять.

### Фаза 2 — config и project

- `config init` создаёт пустой config; `--replace` заменяет явно.
- `project list` и `project add`.
- Устойчивое поле `name` и lazy migration.
- `yaml.Node`, сохранение комментариев, diff и атомарная запись.
- JSON для `project list` и `config validate`.
- Перенести и переиспользовать detection, prompts, validation и path
  confinement из app-коммита `8436ba9` в `project add`.

### Фаза 3 — единый scan и snapshots

- Свести старые scan-команды к новому target resolver.
- Добавить explicit `--all` и убрать неявный выбор всех проектов.
- `--only`, `--execution`, release-age policy и `--fail-on`.
- Adhoc snapshot identity без обязательных git-полей.
- Повысить `updatesnapshot.FormatVersion` с 1 до 2; формат 1 отклонять с
  `exitSnapshot` и подсказкой повторить scan.
- Общий versioned JSON envelope и partial failures.

### Фаза 4 — update

- Один positional `SNAPSHOT_ID` с флагами в любом порядке.
- Общая snapshot validation до environment checks.
- План и подтверждение для workspace и adhoc.
- `--yes`, `--no-input`, `--dry-run`, `--json` как независимые механизмы.
- Container/local adhoc execution и ограниченный atomic copy-back.
- Tests для каждой строки таблицы security-гейтов.

### Фаза 5 — миграция и удаление старого CLI

- Проверить units, timers и scripts.
- Перевести automation с `run` на `scan --json` → `update --yes --json`.
- Удалить старые команды и флаги.
- Обновить README и пользовательскую документацию после стабилизации help.

## Приёмочные критерии

- Новый пользователь по `vuelta` понимает основной двухшаговый workflow.
- Ни одна изменяющая команда не выбирает все проекты неявно.
- `run` отсутствует как поддерживаемая команда; упоминания остаются только в
  плане миграции legacy consumers.
- Флаги работают до и после positional arguments.
- При `--no-input` и в non-TTY prompts невозможны.
- `--json` никогда не меняет авторизацию операции и всегда выдаёт валидный
  JSON, включая ошибки.
- Human-readable output не требуется парсить для автоматизации.
- Update применяет только валидный snapshot и всегда показывает план.
- Snapshot format 1 отклоняется с `exitSnapshot` и actionable-подсказкой.
- Workspace update, commit и push требуют подтверждения или `--yes`.
- Local execution возможен только для adhoc и только через явный флаг.
- Partial scan сохраняет успешные snapshots и возвращает non-zero status.
- Config edits сохраняют комментарии, права и атомарность.
- Все security-гейты имеют fail-closed default и отдельные tests.

## Вне скоупа

- Новый верхнеуровневый wizard `vuelta start`. Это не означает удаление
  существующей логики config-init wizard: она переиспользуется в `project add`.
- Однокомандный `scan + update`.
- Batch apply нескольких snapshots внутри CLI.
- Автоматическое добавление проекта во время `scan`.
- Автоматический fallback с container на local execution.
- Adhoc project tests без доверенного `TestProfile`.
- Изменение протокола `deploy enqueue`/`deploy worker`.
- Ослабление sandbox, policy, egress или release-age проверок.

## Design references

- [Command Line Interface Guidelines](https://clig.dev/)
- [GNU Standards for Command Line Interfaces](https://www.gnu.org/prep/standards/standards.html)
- [Go `flag` package](https://go.dev/pkg/flag/)
- [Terraform plan/apply workflow](https://developer.hashicorp.com/terraform/cli/commands/plan)

## Scope decision — SM-04.13, 2026-11-25

Withdrawn from the active Vuelta scope by [vulnerability focus](../product/architecture/vulnerability-focus.md). Vuelta now exposes scan/fix and configuration helpers. Project verification, scheduled updates, notifications and deployment belong to the consumer (maintenance-worker); deployment reference code is retained in `app/attic/`. Historical requirements below/above do not authorize rebuilding these features in Vuelta.
