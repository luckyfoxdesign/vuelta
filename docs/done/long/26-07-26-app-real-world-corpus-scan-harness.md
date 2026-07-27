**Commits:**
- app `40a9fd0` — "feat: add real-world corpus scan harness"

---
type: task
status: todo
project: app
created: 2026-07-26
area:
  - testing
  - cli
  - acceptance
related_code:
  - app/acceptance/realengine_test.go
  - app/acceptance/matrix.example.yaml
  - app/scripts/real-engine-acceptance.sh
  - app/testdata/fixtures/projects
  - app/cmd/vuelta/scan.go
  - app/cmd/vuelta/scan_config.go
  - app/compose.yml
related_docs:
  - docs/product/architecture/ecosystem-adapters.md
  - docs/product/architecture/app-boundaries-and-trust-model.md
source:
  kind: discussion
---

# Real-World Corpus Scan Harness

**Status:** todo, not started
**Last checked:** 2026-07-27

## Goal

Добавить одну Docker-only команду, которая:

1. проверяет стабильный корпус из 20 публичных GitHub-проектов на закреплённых
   commit;
2. дополнительно находит и проверяет до 5 новых публичных проектов;
3. для каждого проекта выполняет реальные `vuelta scan`;
4. не останавливается после ошибки одного проекта;
5. создаёт рядом `report.json`, `report.md` и ограниченные логи;
6. сравнивает стабильную часть с предыдущим прогоном.

Harness проверяет реальное пользовательское поведение Vuelta: автоматическую
детекцию, onboarding, повторный scan, явное переключение `--stack`, работу
адаптеров и fail-open результаты на настоящих manifest/lockfile.

Полный сетевой corpus-прогон остаётся ручным. Обычные тесты самого harness
входят в стандартный Docker test-контур и не требуют GitHub или registries.

## Scope

### Стабильный корпус

Ровно 20 публичных проектов с разрешающими лицензиями:

- 3 npm;
- 3 pnpm;
- 3 Poetry;
- 3 uv;
- 3 pip-tools;
- 3 requirements;
- 2 Bun capability-кейса.

Yarn не входит в задачу: соответствующего built-in адаптера сейчас нет.

Bun проверяется отдельно как capability contract: Vuelta должна корректно
распознать `node/bun` и вернуть структурированное сообщение о том, что scanner
пока недоступен. Это не `known-fail`; любое отклонение от ожидаемого контракта
считается ошибкой.

Сложные признаки выбираются среди этих же 20 проектов, без увеличения
корпуса:

- monorepo/workspaces;
- вложенный scan root;
- Dockerfile рядом с Node или Python manifest;
- разные поддерживаемые версии lockfile-схем;
- dev/optional dependencies;
- pre-release и нестандартные constraints;
- `requirements.txt` с `-r`, `-c`, `--hash` и URL dependencies;
- manifest без lockfile, если для него можно задать точный ожидаемый
  fail-open contract;
- крупный, но укладывающийся в лимиты проект.

Локальные проекты из соседних `dev/`-репозиториев можно использовать только
как подсказку при выборе типов проектов. В итоговый манифест попадают только
публичные GitHub URL и commit-пины. Приватные и локальные пути не коммитятся.

До фиксации стабильного корпуса подготовить для review таблицу из 20
кандидатов: проект, package manager, лицензия, размер и полезный признак.

### Discovery

Обычный полный прогон дополнительно пытается найти 5 публичных проектов:

- 3 Node: по одному npm, pnpm и Bun;
- 2 Python с разными package manager; пары менеджеров ротируются между
  прогонами.

На поиск даётся не больше 30 кандидатов. Проекты с неподходящей лицензией,
размером, стеком или manager пропускаются. Если GitHub search недоступен либо
найдено меньше 5 проектов, стабильный прогон продолжается, а причина
записывается предупреждением.

Каждый discovery-проект закрепляется на точном commit внутри отчёта, чтобы
его можно было повторить. Удачный проект становится только кандидатом:
автоматически в стабильный манифест он не добавляется.

Ошибка discovery-проекта показывается красной строкой в discovery-разделе,
но не меняет итоговый exit code стабильного regression-прогона.

## User Interface

Основная команда:

```bash
scripts/corpus-scan.sh /absolute/path/to/vuelta-corpus
```

Поддержать:

```bash
scripts/corpus-scan.sh ROOT --stable-only
scripts/corpus-scan.sh ROOT --case NAME
scripts/corpus-scan.sh ROOT --only-failed /absolute/path/to/report.json
```

- обычный запуск: 20 стабильных + до 5 discovery-проектов;
- `--stable-only`: только воспроизводимый стабильный корпус;
- `--case`: один именованный стабильный или ранее записанный discovery-кейс;
- `--only-failed`: повторить стабильные ошибки указанного отчёта.

Фильтры по stack и manager в первую версию не входят.

Отдельная команда:

```bash
scripts/corpus-refresh.sh /absolute/path/to/vuelta-corpus
```

Она находит свежие commit для тех же стабильных проектов, проверяет и
сканирует их, затем создаёт candidate-манифест и понятный diff. Основной
манифест автоматически не изменяется.

## Docker Boundary

На хосте запускается только Docker Compose. `corpus-scan.sh` остаётся простой
обёрткой, а основная логика реализуется на Go внутри контейнера.

В контейнер монтируются:

- явный абсолютный `ROOT`;
- Docker socket из `VUELTA_DOCKER_SOCKET` или `/var/run/docker.sock`;
- стабильный corpus manifest только для чтения;
- исходный `app/` так же, как в существующем real-engine контуре.

Хостовые Go, Node и Python не требуются. Сторонние install/build/test/update
никогда не запускаются. Разрешён только production `vuelta scan`, который
использует существующий scanner sandbox.

До первого проекта harness один раз проверяет Docker endpoint и необходимое
scanner-окружение. Если preflight сломан, прогон сразу завершается одной
инфраструктурной ошибкой вместо десятков одинаковых case failures.

## Storage Layout

```text
ROOT/
├── cache/                         # неизменяемые source cache по URL/commit
└── runs/
    └── YYYYMMDD-HHMMSS/
        ├── report.json
        ├── report.md
        └── logs/
```

- `ROOT` всегда задаётся явно и находится вне workspace/app repos;
- cache и старые runs автоматически не удаляются;
- временная рабочая копия каждого case удаляется после прогона;
- ни cache, ни runs, ни logs не попадают в Git.

Cache переиспользуется только когда URL и commit совпадают. Скан никогда не
выполняется непосредственно в cache: для каждого case создаётся свежая
временная копия. Это не позволяет onboarding/state предыдущего запуска
повлиять на следующий.

## Manifest

`app/acceptance/corpus.example.yaml` имеет строгую версионированную схему.
Неизвестные поля, дубликаты имён и небезопасные значения отклоняются.

Пример формы:

```yaml
schema_version: 1
cases:
  - name: express-npm
    url: https://github.com/expressjs/express
    commit: "<40-char SHA>"
    subdir: ""
    expected_stack: node
    expected_package_manager: npm
    expected_lock_format: npm-v3
    license: MIT
    features:
      - single-package
    scenarios:
      - name: default
        args: []
```

Требования:

- только canonical `https://github.com/<owner>/<repo>` без credentials,
  query и fragment;
- стабильный case всегда содержит полный commit; пустой SHA разрешён только
  во временном refresh/discovery input;
- `name` — безопасный уникальный slug, который нельзя использовать для path
  traversal;
- `subdir` — пустой либо безопасный относительный путь внутри checkout;
- package manager должен соответствовать scope задачи;
- лицензия — MIT, Apache-2.0, BSD или ISC;
- manifest содержит ожидаемый stack/manager/lock format и coverage features;
- стабильный manifest проходит автоматическую проверку распределения 20
  кейсов и сложных features.

Поля `expect: known-fail` и `known_fail_ref` не используются. Известные
ошибки не скрываются: стабильный прогон остаётся красным и сохраняет их в
отчёте.

## Safe Fetch And Verification

Перед scan Go-раннер автоматически проверяет manifest и source; отдельный
`corpus-verify.sh` не создаётся.

Для каждого проекта:

- только HTTPS GitHub;
- shallow fetch точного commit, без tags и submodules;
- `GIT_TERMINAL_PROMPT=0`, `GIT_LFS_SKIP_SMUDGE=1`;
- отключены credential helpers, hooks, filters, recursive submodules и
  небезопасные Git protocols;
- Git получает минимальное окружение без унаследованных credentials и
  executable-selection overrides;
- после fetch проверяется точный HEAD commit;
- clone/check-out ограничен таймаутом и размером;
- checkout после shallow fetch должен занимать не больше 50 МБ;
- проверяются только разрешённые marker/license paths; harness не читает
  `.env*`, ключи и другие secret-like файлы.

Проект, который не прошёл проверку, не сканируется. Для стабильного case это
красная ошибка; для discovery — записанный discovery result.

## Scan Scenarios

По умолчанию выполняется полный `vuelta scan`, без `--only`. Сужение до
`packages` или `vulnerabilities` допускается только у явно описанного
специального scenario.

Обычный case сканируется два раза в одной свежей рабочей копии:

1. первый проход проверяет auto-detection и onboarding;
2. второй проход без `--stack` проверяет повторный scan уже настроенного
   проекта.

`--stack` нельзя автоматически добавлять всем кейсам: это скрывает дефекты
auto-detection.

Два специальных multi-stack кейса проверяют переключение закреплённого
выбора:

- Docker + Node: onboarding/scan, затем `--stack node`, затем scan без флага;
- Docker + Python: onboarding/scan, затем `--stack python`, затем scan без
  флага.

Последний проход должен сохранить выбранный Node/Python без повторного
`--stack`. Все проходы записываются в отчёт.

Каждый проход:

- использует `--json --internal-no-input --internal-no-color`;
- имеет timeout 5 минут;
- запускается последовательно; параллельный режим в первую версию не входит;
- имеет hard limit 5 МБ на вывод;
- после завершения проверяется по Git diff/status.

Разрешены только ожидаемые onboarding/private-state изменения:
`.vuelta.yaml`, точная запись Vuelta в `.gitignore` и `.vuelta/`. Изменение
manifest, lockfile или source считается красной security/regression ошибкой.

## Classification And Exit Code

Нужно хранить отдельно:

- **observed result**: clone/validation result, exit code, JSON envelope,
  stages, diagnostics, warnings, timeout и duration;
- **verdict**: stable pass/fail либо discovery pass/finding.

Для стабильного корпуса:

- exit 0 не гарантирует pass: `error`, failed stage и diagnostics всё равно
  проверяются;
- exit 5 записывается как findings, а не crash;
- exit 6 (`partial`) считается fail, кроме узкого заранее описанного
  capability/fail-open контракта; новая partial-деградация всегда красная;
- exit 4 после успешного общего preflight считается case/config failure;
- exit 7 записывается отдельно как image-scan requirement;
- timeout, clone failure, invalid/oversized JSON и любой неожиданный status
  считаются fail;
- итоговый exit code ненулевой при любой stable failure;
- discovery findings сами по себе итоговый exit code не меняют.

## Reports

`report.json` имеет собственный `schema_version`, детерминированный порядок и
содержит:

- время и ID прогона;
- app/Vuelta revision;
- manifest hash;
- Docker OS/architecture и scanner/toolchain identity;
- stable/discovery source, URL, commit и subdir;
- scenario/pass number;
- argv в структурированной безопасной форме;
- exit code, duration, observed category и verdict;
- ограниченный разобранный envelope;
- errors, failed stages, diagnostics и warnings;
- безопасную команду воспроизведения;
- ссылку на лог.

`report.md` содержит:

- общую stable/discovery сводку;
- короткую строку для каждого проекта;
- подробную таблицу всех stable failures/partials;
- отдельный discovery-раздел;
- обычную ссылку на проект и ссылку на точный commit;
- scenario/pass, exit code, короткую причину, reproduce command и log path;
- сравнение с последним завершённым стабильным отчётом:
  новые ошибки, исправившиеся проекты и неизменившиеся результаты;
- duration каждого прохода;
- warning, если сопоставимый проход стал более чем в два раза медленнее.

Замедление само по себе не делает прогон красным.

Логи и отчёты:

- никогда не содержат прочитанные harness содержимое файлов проекта;
- используют только bounded stdout/stderr Vuelta и служебные данные;
- удаляют ANSI/control characters;
- экранируют Markdown;
- ограничивают длину сообщений и stderr tail;
- не включают environment или credentials.

## Harness Tests

Основная логика должна быть отделена от shell/Docker wrapper и иметь быстрые
offline unit-тесты с fake Git/fake scanner.

Минимальное покрытие:

- строгий manifest parsing и coverage validation;
- unsafe URL/name/subdir;
- cache hit и свежая рабочая копия;
- timeout одного case с продолжением остальных;
- broken/oversized JSON;
- 5 МБ output limit;
- classification exit 0/4/5/6/7 и failed stages;
- stable failure против non-blocking discovery finding;
- два onboarding-прохода;
- stack switch и сохранение выбора;
- запрет неожиданных filesystem changes;
- report JSON/Markdown generation;
- сравнение с предыдущим отчётом;
- sanitization control characters/Markdown/path/message;
- отсутствие автоматического удаления cache и run history.

Эти тесты входят в:

```bash
docker compose run --rm test
docker compose run --rm race
docker compose run --rm lint
```

Полный сетевой corpus scan в обычные `test`/`race`/`lint` не входит.

## Implementation Order

1. Реализовать строгую manifest/report модель и offline harness-тесты.
2. Добавить безопасный Git fetch, immutable cache и временные рабочие копии.
3. Добавить Docker wrapper и общий environment preflight.
4. Добавить двухпроходный scan, stack-switch scenarios и filesystem
   invariants.
5. Добавить versioned JSON/Markdown reports и сравнение предыдущего run.
6. Добавить bounded discovery search и разделить stable/discovery verdict.
7. Добавить reviewable `corpus-refresh.sh`.
8. Подготовить и показать таблицу из 20 публичных кандидатов.
9. После review закрепить commit, проверить лицензии/размер/coverage и
   заполнить стабильный manifest.
10. Обновить `app/README.md` и `app/PROJECT_MAP.md`.

## Definition Of Done

- [ ] Одна Docker-only команда сканирует 20 стабильных и до 5 discovery
  проектов без хостовых Go/Node/Python.
- [ ] Стабильный manifest содержит ровно согласованное распределение
  менеджеров, полные commit-пины, лицензии и coverage features.
- [ ] Yarn отсутствует; два Bun capability-кейса проверяют точный
  структурированный контракт.
- [ ] До фиксации manifest список 20 кандидатов показан для review.
- [ ] Отдельный verify script не нужен: scan автоматически валидирует
  manifest, URL, commit, license, size и markers.
- [ ] Source cache переиспользуется, но scan всегда идёт по свежей временной
  копии; временные копии после run удаляются.
- [ ] Каждый обычный case проходит onboarding scan и повторный scan.
- [ ] Два multi-stack case проверяют Docker→Node и Docker→Python, а затем
  сохранение выбора без `--stack`.
- [ ] Timeout одного прохода — 5 минут; кейсы запускаются последовательно.
- [ ] Падение одного проекта не прерывает остальные.
- [ ] Любая stable failure/неожиданный partial делает итоговый exit code
  ненулевым; `known-fail` исключений нет.
- [ ] Discovery failure видна в отчёте, но не ломает stable exit code.
- [ ] Report JSON/Markdown создаются в новой timestamped папке на каждый run.
- [ ] Отчёт показывает обе GitHub-ссылки, commit, scenario/pass, exit code,
  причину, reproduce command и log path.
- [ ] Отчёт сравнивается с предыдущим стабильным run и показывает performance
  warnings без performance failure.
- [ ] Output каждого прохода ограничен 5 МБ; reports/logs bounded и
  sanitized.
- [ ] Scan не изменяет manifest/lock/source; неожиданный diff — красная
  ошибка.
- [ ] Cache и старые runs не удаляются автоматически.
- [ ] `corpus-refresh.sh` предлагает проверенные новые commit, но не меняет
  основной manifest автоматически.
- [ ] Offline harness tests, `lint`, `test` и `race` проходят через Docker.
- [ ] Полный corpus scan остаётся ручным.

## Verification

- Урезанный stable manifest: npm, Poetry, requirements и Bun capability.
- Битый SHA: stable failure, остальные cases продолжаются.
- Небезопасный URL/name/subdir: manifest отклоняется до clone.
- Проект больше 50 МБ: stable failure или discovery rejection.
- Первый и второй scan присутствуют в report и различают onboarding state.
- Multi-stack case сохраняет Node/Python после явного `--stack`.
- Намеренный scan diff manifest/lockfile вызывает stable failure.
- Timeout 5 минут не останавливает следующий case.
- Вывод больше 5 МБ классифицируется как `output-too-large`.
- Exit 0 с failed stage не проходит как success.
- Неожиданный exit 6 считается stable failure.
- Недоступный GitHub search оставляет stable run рабочим и пишет warning.
- Discovery failure не меняет stable exit code.
- Второй запуск использует source cache, но получает свежие worktrees.
- Новый run создаёт новую папку и сравнивается с предыдущим report.
- `--case` и `--only-failed` воспроизводят выбранные результаты.
- Refresh создаёт candidate manifest/diff без изменения основного manifest.

## Documentation

- `app/README.md`: короткая инструкция запуска, режимы, storage и reports.
- `app/PROJECT_MAP.md`: новые команды и файлы.
- `app/acceptance/corpus.example.yaml`: стабильный версионированный manifest.

## Related

- Существующий real-engine harness:
  `app/acceptance/realengine_test.go`,
  `app/scripts/real-engine-acceptance.sh`
- Синтетические fixtures: `app/testdata/fixtures/projects/`
- Адаптеры: `docs/product/architecture/ecosystem-adapters.md`
- Trust boundary:
  `docs/product/architecture/app-boundaries-and-trust-model.md`

[Short summary](../short/26-07-26-app-real-world-corpus-scan-harness.md)
