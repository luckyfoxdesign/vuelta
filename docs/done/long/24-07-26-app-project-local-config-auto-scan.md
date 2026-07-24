**Commits:**
- app `7286464` — "feat: add project-local zero-setup scan"

---
type: task
status: todo
project: app
created: 2026-07-24
area:
  - cli
  - configuration
  - onboarding
  - security
related_code:
  - app/cmd/vuelta/main.go
  - app/cmd/vuelta/cli.go
  - app/cmd/vuelta/scan.go
  - app/cmd/vuelta/update.go
  - app/internal/config
  - app/internal/configinit
  - app/internal/adhoc
  - app/internal/updatesnapshot
related_docs:
  - app/README.md
  - app/PROJECT_MAP.md
  - docs/runbook-local.md
source:
  kind: discussion
---

# Project-Local Config And Zero-Setup Scan

**Status:** todo, not started

## Goal

Сделать `vuelta scan` основным zero-setup сценарием внутри проекта:

- CLI использует проектный `.vuelta.yaml`;
- если конфига ещё нет, но выбранная директория однозначно распознаётся как поддерживаемый проект, CLI атомарно создаёт конфиг и использует его в этом же запуске;
- Git не является обязательным признаком проекта и не блокирует vulnerability/package scan;
- если директория не похожа на проект или является слишком широкой/системной, CLI ничего не создаёт и показывает точную команду с `--directory` и будущий путь конфига.

Ожидаемый основной сценарий:

```bash
cd /path/to/project
vuelta scan
```

Первый запуск:

```text
Created project config: /path/to/project/.vuelta.yaml
Scanning /path/to/project...
```

Последующие запуски используют тот же конфиг без дополнительных аргументов.

## Product Decisions

### Project identity does not require Git

Проект определяется содержимым выбранной директории, а не наличием `.git`.

Положительными признаками являются поддерживаемые root-level файлы, например:

- `package.json` вместе с поддерживаемым lock-файлом;
- `pyproject.toml` вместе с `poetry.lock` или `uv.lock`;
- `requirements.in`/`requirements.txt` и поддерживаемые scan-only варианты;
- `Dockerfile`;
- поддерживаемый Compose-файл;
- существующий валидный `.vuelta.yaml`.

Git metadata может дополнять конфиг branch/remote и открывать Git-зависимые функции, но не участвует в минимальном решении «можно ли сканировать эту папку».

### Exact selected root

Без `--directory` выбранной директорией является canonical current working directory. С `--directory PATH` выбранной директорией является canonical указанный путь.

Автоматическое onboarding-обнаружение:

- проверяет только выбранный root и явный allowlist имён файлов;
- не обходит parent directories;
- не ищет соседние проекты;
- не рекурсивно сканирует домашнюю или системную директорию;
- не следует manifest/config symlink.

Поддержку запуска из произвольной вложенной директории можно добавить отдельно только с явным и ограниченным root-resolution contract.

### Project policy versus machine trust

Нельзя просто перенести текущий монолитный пользовательский config в репозиторий. Перед реализацией нужно определить и протестировать границу:

- `.vuelta.yaml` хранит только project-scoped policy и относительный workspace path;
- пользовательская OS config/state directory хранит machine-scoped trust и state: approved Docker endpoint/daemon identity, snapshot storage и другие локальные authority values;
- project-controlled config не может выбирать host socket, executable path, credential source или ослаблять machine security policy;
- секреты не хранятся ни в проектном, ни в пользовательском YAML; допустимы только уже allowlisted имена переменных окружения.

Workspace path в `.vuelta.yaml` записывается как `.` и всегда разрешается относительно директории самого конфига, а не process CWD. Snapshot/config identity использует canonical resolved root, поэтому повторный запуск из другого CWD с явным `--config` остаётся стабильным.

### Config selection precedence

Для local scan приоритет фиксирован и не допускает незаметного выбора другого workspace:

1. Явный `--config PATH`.
2. `.vuelta.yaml` выбранной директории.
3. Если локального конфига нет — безопасное обнаружение и создание `.vuelta.yaml`.

Глобальная multi-workspace конфигурация остаётся отдельным сценарием для `scan --all`, `scan --project`, scheduler и административных команд. Обычный `vuelta scan` не должен молча fallback-иться на глобальный workspace и сканировать другой путь.

Backward compatibility для существующих global config flows должна быть явной, протестированной и описанной в help/migration note.

## First-Run Algorithm

1. Разобрать аргументы и определить точный selected root.
2. Если передан `--config`, использовать только его; автоматически не создавать другой файл.
3. Если `<selected-root>/.vuelta.yaml` существует:
   - потребовать regular non-symlink file;
   - безопасно загрузить и провалидировать его;
   - разрешить `.` относительно config directory;
   - запустить scan.
4. Если локального конфига нет:
   - проверить, разрешено ли автосоздание в selected root;
   - проверить allowlisted project markers;
   - выполнить детерминированное stack/package-manager обнаружение без требования `.git`;
   - полностью собрать и провалидировать config в памяти;
   - при неоднозначности ничего не писать и запросить конкретный выбор;
   - атомарно создать `.vuelta.yaml` без overwrite и symlink traversal;
   - напечатать canonical путь созданного файла;
   - продолжить текущий scan с уже загруженным in-memory config.
5. Если machine-scoped Docker trust ещё не настроен, не доверять ambient Docker автоматически. Сохранить проектный конфиг и показать существующий безопасный bootstrap flow; после однократного bootstrap обычный `vuelta scan` должен быть достаточен.

Создание конфига — единственное документированное onboarding-исключение из read-only обещания команды `scan`. Scan не изменяет manifest, lock-файлы или исходный код проекта.

## Unsafe Directory Guard

Автосоздание требует одновременно:

- directory является canonical existing directory;
- directory не является symlink;
- найден хотя бы один поддерживаемый project marker;
- detection даёт безопасный и однозначный scan profile;
- config target не существует;
- config можно создать как обычный файл без traversal через symlink components.

Даже при случайно найденном marker автосоздание запрещено в слишком широких корнях:

- filesystem root;
- сама домашняя директория пользователя;
- корни временных директорий, но не обязательно их project subdirectories;
- системные roots macOS/Linux/Windows (`/System`, `/usr`, `/etc`, Windows directory, Program Files и эквиваленты);
- OS/user config, cache и credential roots.

Список должен быть platform-aware и тестироваться через injectable path/environment boundary. Guard не должен читать содержимое credential/config directories.

Ошибка вне проекта должна быть actionable:

```text
Vuelta did not find a supported project in /current/path.

Specify the project directory:
  vuelta scan --directory /path/to/project

The project config will be created at:
  /path/to/project/.vuelta.yaml
```

CLI не должен предлагать записать конфиг в текущую системную директорию.

## Gitless Behavior

Отсутствие `.git`:

- не является validation error для project-local config;
- не блокирует dependency, vulnerability и image scanning, если нужные входные файлы присутствуют;
- не заставляет CLI читать parent directories в поисках Git repository;
- отражается в machine-readable result capabilities/warnings только там, где это влияет на результат.

Git-зависимые функции должны деградировать локально:

- branch/remote/push и Git-based verification недоступны с конкретной причиной;
- невозможность создать Git-bound update snapshot не скрывает scan findings и package candidates;
- scan возвращает `scan_only` или другой документированный capability status, а не общий `config_unreadable`;
- добавление Git позднее не требует пересоздавать проектный config, если обнаруженный project profile не изменился.

Полноценный non-Git mutation workflow не входит в задачу, если он требует расширения текущего update security contract. Его можно вынести отдельно; scan без Git обязан работать в рамках этой задачи.

## Implementation Steps

1. Зафиксировать schema ownership matrix для project config и machine config/state; определить backward-compatible loading/migration contract для существующего `~/.config/vuelta/config.yaml`.
2. Добавить безопасный project config resolver с указанным приоритетом, config-relative path resolution и точным selected-root contract.
3. Разделить project detection от Git metadata discovery: убрать обязательную `.git` проверку из scan onboarding/validation, оставив Git-dependent поля и capabilities опциональными.
4. Реализовать platform-aware unsafe-root guard и детерминированное root-level marker detection без parent/repository traversal.
5. Реализовать in-memory build, полную validation и atomic no-overwrite запись `.vuelta.yaml`, после которой первый `scan` продолжается в том же процессе.
6. Обновить scan target resolution, snapshot capability reporting и Gitless failure isolation, чтобы findings/candidates сохранялись при недоступных Git stages.
7. Обновить CLI help, human/JSON errors, README, local runbook и project map; явно описать первое write-исключение и machine bootstrap prerequisite.
8. Добавить unit, integration и CLI golden tests; выполнить Docker test/race/lint проверки.

## Definition Of Done

- [ ] В поддерживаемом проекте без `.vuelta.yaml` команда `vuelta scan` создаёт `<project>/.vuelta.yaml` и использует его в этом же запуске.
- [ ] Повторный `vuelta scan` использует существующий локальный config и не переписывает его.
- [ ] `vuelta scan --directory PATH` создаёт/использует config только в canonical выбранном `PATH`.
- [ ] Проект без `.git`, но с однозначным поддерживаемым manifest/lock profile, проходит vulnerability/package scan.
- [ ] Отсутствие Git не превращается в общий config error и не скрывает найденные candidates/findings.
- [ ] Git-зависимые capabilities в non-Git проекте отключаются с понятным human и machine-readable reason.
- [ ] `.` в project config разрешается относительно `.vuelta.yaml`, независимо от process CWD.
- [ ] Явный `--config` имеет высший приоритет и никогда не вызывает неявное создание соседнего config.
- [ ] Обычный local `scan` не выбирает молча unrelated workspace из global config.
- [ ] Неоднозначное обнаружение не создаёт частичный config и перечисляет необходимые явные параметры.
- [ ] В filesystem/home/system/temp/config roots автосоздание запрещено, даже если там случайно присутствует marker.
- [ ] Project config не может переопределить machine Docker authority, credential source или host executable policy.
- [ ] Запись config защищена от overwrite, symlink target/parent traversal и partial file after crash.
- [ ] Human output сообщает canonical созданный/использованный config path.
- [ ] JSON first-run/error output сохраняет валидный versioned envelope без смешивания prose в stdout.
- [ ] Существующие `--all`, `--project`, scheduler и explicit global config workflows сохраняют документированное поведение.
- [ ] README/help больше не утверждают безоговорочно, что первый `scan` никогда ничего не записывает.

## Regression Tests

- Empty temp project с `package.json` + одним поддерживаемым lock-файлом без `.git`: config создаётся, scan продолжает работу.
- Python Poetry/uv/pip-tools и Docker/Compose Gitless fixtures: detection не зависит от Git.
- Existing `.vuelta.yaml`: byte-for-byte не меняется после повторного scan.
- Config с `path: .`, запуск с другим CWD и явным `--config`: target остаётся config-relative.
- Одновременно присутствуют несколько поддерживаемых lock profiles: config не создаётся, ошибка перечисляет выбор.
- Manifest без lock-файла и пустая папка: config не создаётся, вывод содержит `--directory` и ожидаемый config location.
- Exact filesystem root, home root, temp root и platform system roots с fake marker: write не выполняется.
- Project subdirectory внутри home/temp root: допускается при положительном detection и отсутствии других blockers.
- `.vuelta.yaml` symlink, symlink parent component, concurrent creator и pre-existing target: fail closed без overwrite.
- Hostile project config пытается выбрать Docker socket, credential variable или executable: отклоняется до host/network action.
- Explicit `--config` рядом с отсутствующим local config: никакой local file не появляется.
- Legacy global config: `scan --all`, `scan --project`, scheduler и explicit selection продолжают проходить.
- Gitless scan с candidates: candidate result сохраняется, Git-bound snapshot/update capability получает структурированную причину.
- Human и JSON golden tests покрывают created, reused, ambiguous, unsafe-root, unsupported-project и machine-bootstrap-required cases.

## Verification

```bash
cd app
docker compose run --rm test
docker compose run --rm race
docker compose run --rm lint
```

Дополнительно проверить CLI вручную в disposable fixtures для macOS/Linux path semantics, не используя host package managers и не читая ambient Docker/Git credentials.

## Traceability

`24-07-26-app-project-local-config-auto-scan` → `.vuelta.yaml` project policy → automatic safe onboarding → Git-optional scan → explicit machine trust boundary.

[Short summary](../short/24-07-26-app-project-local-config-auto-scan.md)
