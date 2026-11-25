---
type: architecture
status: done
project: app
created: 2026-07-19
area:
  - architecture
  - security
  - configuration
source:
  kind: discussion
---

# Границы проекта, модель угроз и асимметрия scan/update

**Решение принято:** 2026-07-19.

## Что такое vuelta

One-shot CLI **одного оператора на его собственной машине**: сканирует явно
зарегистрированные проекты на устаревшие зависимости и уязвимости, применяет
один reviewed snapshot обновлений в контейнерах, гоняет тесты, коммитит,
пушит, уведомляет.

Vuelta — **не** сервис, **не** multi-tenant продукт и **не** дистрибутив
конфигураций. Любая фича, имеющая смысл только для «многих незнакомых друг с
другом пользователей», находится за границей проекта.

## Модель угроз

Единственная граница доверия:

- **Доверяем**: оператору и его машине — `config.yaml`, локальному Docker
  daemon, локальным файлам и ключам оператора.
- **Не доверяем**: коду и файлам сканируемого/обновляемого проекта, ответам
  package registries, выводу дочерних процессов, содержимому контейнеров.

Явно **вне** модели угроз (от этого не защищаемся кодом):

- «вредоносный `config.yaml`» — конфиг пишет оператор, это его машина;
- компрометация машины оператора — на этом уровне игра уже проиграна;
- компрометация собственных репозиториев оператора;
- «пользователь скачал не тот конфиг» — конфиги не распространяются вообще
  (см. ниже), значит и защищать нечего.

Защита конфига — локальная и достаточная: права файлов, структурная
валидация, никаких секретов внутри. Криптографическая цепочка доверия для
конфигов/профилей (подписи, anti-rollback, ротация ключей) — вне границ
проекта.

## Асимметрия scan/update

- **`scan` — read-only относительно manifest/lock/source и должен работать
  всегда.** Явные исключения — reviewable onboarding (`.vuelta.yaml` и exact
  `/.vuelta/` в корневом `.gitignore`) и private operational state внутри
  `.vuelta/`: bounded `last-scan.md`, ready snapshot JSON и cleanup только
  распознанных expired snapshots.
  Ошибка совместимости, неизвестный стек, недостающий профиль — это
  **частичный результат + warning**, а не отказ. Fail-closed в scan-пути
  допустим только там, где реально исполняется недоверенный код (контейнер
  сканера остаётся hardened).
- **`update` — единственное место строгости.** Он меняет файлы, запускает
  чужие тесты, коммитит и пушит. Здесь остаются pinned digests, sandbox,
  allowlists, egress-политика, snapshot review и fail-closed на каждом шаге.

Target выбирается до snapshot authority: exact cwd либо `--directory`, без
parent walk, sweep соседних workspaces или global state. Только после этого
CLI bounded-перечисляет `<target>/.vuelta/snapshots/`; `--snapshot ID` уточняет
plan внутри того же target и не может перенаправить filesystem authority.
Newest invalid/stale/expired plan не вызывает fallback на старый.

## Граница project и machine config

В обычном project-local потоке (`scan`, `project verify init`, `update local`)
effective config собирается для одного exact target:

| Источник | Владеет |
|---|---|
| `<target>/.vuelta.yaml` | всей workspace policy: identity стека и package manager, verification, Git/workflow intent, project allowlists и image intent |
| default machine `config.yaml` | Docker trust, state, egress, update/security defaults, credentials-by-variable-name и toolchain profiles |

У совпавшей по canonical path legacy-записи `machine.workspaces[]` учитывается
только machine-owned `toolchain_profile`. Её name, stack, package manager,
verification и остальные project-поля не подменяют `.vuelta.yaml` и не
порождают warnings. Legacy `machine.git.allowed_changed_paths` также не
используется как fallback: project allowlist обязан находиться в
`.vuelta.yaml`, тогда как `git.push_mode` остаётся machine-owned. Переданный
target и `<target>/.vuelta.yaml` должны точно совпадать; CLI не ищет project
config в родительских каталогах.

Project-local команды читают machine config без side effects: они не
мигрируют и не переписывают его. Legacy schema требует отдельного reviewed
`vuelta config migrate`. В JSON project selection имеет `scope: project`,
`path` выбранного `.vuelta.yaml` и отдельный `machine_config` authority path.

Лакмус для любой новой проверки: *«если она сработает ложно, сломается ли
`vuelta scan -p project` на честном проекте?»* Если да — проверка переезжает
в update-путь или становится warning.

## Профили — кэш детекции, а не входное требование

- Built-in adapter из явного `internal/ecosystems/catalog` читает только свои
  allowlisted root manifest/lock inputs, а `internal/toolchain` резолвит
  профиль **на лету**: adapter-owned декларативный default
  runtime-образов плюс локальная on-demand сборка scanner-образа из embedded
  Dockerfile. Результат кэшируется локально.
- `update.toolchain_profiles` в `config.yaml` — только **явный operator
  override** для исключений. Дефолт — конвенция, конфиг — исключение.
- Snapshot по-прежнему пин-ится к разрешённому профилю; drift проверяет
  `update` (fail closed), а не `scan`.

Полная граница capability adapters, security ownership и процедура добавления
новой пары: [Built-in ecosystem adapters](ecosystem-adapters.md).

## Конфиги локальны и не распространяются

Vuelta не имеет и не будет иметь механизма распространения
конфигураций/профилей: ни подписанного каталога, ни `catalog sync`, ни
публикации curated-профилей. Причины:

- комбинаторика реальных окружений (runtime × manager × lock format ×
  platform × policy) делает любой глобальный каталог неадаптивным по
  построению — правильный ответ генерируется из самого проекта;
- ответственность за то, что оператор скачивает и кладёт себе в конфиг,
  лежит на операторе, а не на CLI;
- для аудитории из одного оператора цена доверенной цепочки распространения
  (подписи, freshness, anti-rollback, ротация ключей, каталог-репо с CI)
несоизмерима с пользой.

## Несколько доверенных Docker-эндпоинтов (решение 2026-11-25)

Машинный конфиг хранит `docker.developer_endpoints`: упорядоченный список
записей `socket` / `expected_daemon`, максимум 16. Старый одиночный
`docker.developer` читается без миграции; одновременное заполнение двух форм
и дубли путей после лексической нормализации запрещены.

`environment bootstrap --socket PATH` после явного подтверждения добавляет
новую запись в конец либо обновляет совпавший путь на прежнем месте.
При добавлении к старому конфигу его прежняя запись становится первой в списке.
Повторное подтверждение неизменённой записи не переписывает файл.
Правка остаётся атомарной и сохраняет несвязанные настройки и комментарии.

При первой Docker-операции выбирается первый доступный доверенный эндпоинт.
Отсутствующий сокет или неудачный connection/version probe разрешает переход
к следующей записи. Небезопасные права, некорректные данные идентичности,
несовпадение ID, версии, платформы, API или security options останавливают
операцию без fallback. Если ни один эндпоинт не отвечает, ошибка перечисляет
проверенные записи. Выбор закреплён на время вызова CLI; пользовательские
команды не повторяются на другом демоне после ошибки.

Для каждого кандидата применяется прежняя изоляция Docker CLI и проверка
идентичности. Фоновая очистка получает выбранный родителем сокет, находит
его в доверенном конфиге и проверяет соответствующую идентичность; она
не выбирает другой runtime при изменении доступности. Неизвестные сокеты,
Docker contexts и переменные окружения не расширяют доверие.

## Docker CLI: проверенный файл и имя процесса (решение 2026-11-25)

`internal/dockerexec` выбирает `docker` один раз, раскрывает симлинки и
проверяет **раскрытый** файл: обычный исполняемый, без записи для группы и
остальных, владелец. Запускается ровно этот файл (`cmd.Path`), но с
`argv[0] = "docker"`.

Причина: OrbStack ставит `docker` как симлинк на единый multi-call бинарь
`docker-tools`, который выбирает поведение по `argv[0]`. Запуск под раскрытым
именем давал `unsupported argv0` и ломал `bootstrap` и все Docker-команды.

Выбранный вариант — менять только имя процесса, а не отказываться от
`EvalSymlinks`. Вариант «не раскрывать симлинк и проверять и ссылку, и цель»
отвергнут: проверка и запуск разошлись бы по путям, а для ссылки в
записываемом каталоге это новое окно подмены. `argv[0]` не даёт файлу
никаких новых прав, поэтому модель доверия не ослабляется.

Окно между проверкой и запуском сужено: перед каждым запуском (включая
пробу демона) `Executor` повторно делает `os.Stat` и требует тот же inode,
режим, размер и mtime, иначе `approved Docker CLI changed after verification`.
Остаточный риск: подмена между этим `Stat` и `exec` внутри одной
операции не исключена (запуск по пути, не по дескриптору). Права
родительских каталогов не проверяются; атакующий с записью в них уже
находится внутри границы доверия к оператору и его машине.

## Целевой опыт (acceptance-критерий проекта)

Свежая машина → `vuelta config init` → `vuelta scan -p project` — работает с
первого раза на обычном node/python-проекте. Ноль digest'ов, вписанных
руками.

## Фазирование (решение 2026-07-19)

Работа идёт строго по фазам; фаза 2 не начинается, пока фаза 1 не «как часы».

- **Фаза 1 — только scan.** Единственный milestone: acceptance-критерий выше
  выполняется стабильно на реальных проектах. В scope: детекция, on-the-fly
  резолв профилей, локальная сборка scanner-образов, fail-open диагностика,
  scan summary/`--json`. Snapshot по-прежнему создаётся scan'ом (это его
  выход), но всё, что исполняется только в `update` — drift-проверки,
  sandbox-обновления, тесты проектов, commit/push, autofix, gitops —
  **заморожено**: ни новых фич, ни рефакторингов update-пути, кроме починки
  сломанной сборки/тестов.
- **Фаза 2 — update.** Начинается после фазы 1; вся строгость (pinned
  digests, drift rejection, allowlists, review) живёт здесь.
- Optional-hardening задачи из `docs/backlog/todo/security/` остаются
  отложенными и не входят в фазу 1.

## Последствия для backlog (2026-07-19)

- **Отклонено**: `18-07-26-app-remote-profile-catalog` (перемещено в
  `docs/ideas/`), `17-07-26-app-toolchain-profile-suggest-command`,
  `17-07-26-app-toolchain-profile-build-command` — все три существовали
  только чтобы обслуживать ручное/распространяемое курирование профилей.
- **Переписано**: `17-07-26-app-toolchain-capability-profiles` →
  `docs/backlog/todo/19-07-26-app-phase1-2-adaptive-toolchain-resolution.md`
  (fail-closed резолвер заменён на on-the-fly дефолты + override).
- **Сужено**: `17-07-26-app-phase1-3-self-contained-package-scanner-images` — без
  released registry и мультиплатформенных digest'ов в конфиге; образы
  собираются локально on demand.
- **Фаза 1**: `19-07-26-app-phase1-2-adaptive-toolchain-resolution` сужена до
  scan-пути; update-drift часть вынесена в фазу 2.
- **План фазы 1** — номер шага зашит в имя файла (`phase1-N`) и в
  `Order:`-строку каждой задачи:
  1. `19-07-26-app-phase1-1-scan-failopen-audit` — инвентарь и разбор
     жёстких отказов scan-пути *(done)*;
  2. `19-07-26-app-phase1-2-adaptive-toolchain-resolution` — on-the-fly
     резолв профилей;
  3. `17-07-26-app-phase1-3-self-contained-package-scanner-images` —
     параллельно шагу 2, её Dockerfile-вход;
  4. `19-07-26-app-phase1-4-python-requirements-vulnerability-scan` —
     независимый CVE input для обычного `requirements.txt`;
  5. `19-07-26-app-phase1-5-python-requirements-package-scan` — безопасный
     scan-only поиск package candidates для `requirements.txt`;
  6. `19-07-26-app-phase1-6-adhoc-docker-scan-bootstrap` — onboarding
     trusted Docker endpoint и управляемый egress для установленного CLI;
  7. `19-07-26-app-phase1-7-config-schema-migration` — явная миграция
     legacy config после стабилизации нового runtime/config contract;
  8. `19-07-26-app-phase1-8-park-phase2-code` — ненужный phase-2 код
     переезжает в gitignored `app/attic/`, а не удаляется;
  9. `17-07-26-app-phase1-9-linux-engine-scan-smoke` — финальная
     real-engine верификация всей phase-1 цепочки.
