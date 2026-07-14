**Commits:**
- app `9b0830c` — "fix: add regression test for tracked symlink sandbox escape"

---
type: task
status: todo
project: app
created: 2026-07-14
area:
  - security
related_code:
  - app/internal/localupdate
  - app/internal/sandbox
  - app/internal/egress
  - app/internal/updater
  - app/internal/deployworker
  - app/internal/autofix
  - app/internal/config
  - app/internal/updatesnapshot
---

# Аудит безопасности: пути CLI, касающиеся машины пользователя

**Status:** todo, not started
**Last checked:** 2026-07-14

## Goal

Независимое adversarial-исследование уязвимостей в тех путях `vuelta`, которые напрямую скачивают, устанавливают или обновляют что-либо на машине пользователя (`vuelta package local`, резолв менеджера через host `PATH`, install/lifecycle-скрипты, egress-прокси, деплой-воркер). Цель — получить письменный отчёт об уязвимостях до того, как CLI начнёт запускаться без присмотра на реальных машинах: RCE, path traversal/symlink escape, command/argument injection, утечка credentials/env, обход проверки подписи, TOCTOU в backup/restore, обход egress-allowlist, эскалация привилегий через Docker-флаги.

## Context

Vuelta — Go CLI, которая сканирует, обновляет, тестирует и деплоит зависимости других проектов. Основной пайплайн работает внутри sandboxed, non-root, capability-dropped, egress-restricted Docker-контейнеров без унаследованных host env/credentials (см. `app/README.md`, раздел "Runner isolation"). Уже прошло несколько раундов хардненинга: удаление shell injection из updater argv (`13-07-26-app-fix-updater-command-isolation`), изоляция autofix-контейнера (`13-07-26-app-init-c-safety`), границы compose-политики (`13-07-26-app-fix-compose-policy-boundaries`), целостность package-update снапшотов (`14-07-26-app-package-update-snapshots`).

Но часть путей явно документирована как работающая напрямую с хостом, а не внутри Docker:

- `internal/localupdate/` (`vuelta package local`) — "deliberately less isolated... resolves the manager only from system PATH... never runs a shell", но реально запускает subprocess пакетного менеджера против реального каталога проекта; `--allow-scripts` — явный opt-in на "third-party code execution on the host".
- `internal/sandbox/` — распаковывает `git archive` во временный каталог; заявлено, что `.git`, untracked/ignored файлы, `.env*`, host credentials, сокеты и симлинки внутрь runner'а не попадают. Это утверждение нужно проверить adversarial-способом, а не принимать на веру.
- `internal/egress/` — fail-closed forward-прокси с allowlist реестров; проверить, нельзя ли обойти его изнутри update-контейнера (DNS rebinding, редиректы, IP-литералы, IPv6, обнуление proxy env var).
- `internal/deployworker/` — принимает Ed25519-подписанные queue-записи или GPG-подписанные теги перед pull и запуском образа; проверить, что верификация подписи реально не обходится (algorithm confusion, путь без подписи, подмена digest после верификации, обман rollback-логики).
- `internal/autofix/` — скармливает недоверенный вывод тестов/диффы `claude -p`; проверить, что у песочницы контейнера действительно нет пути к эскалации (сеть, лишние тулы, секреты), даже если недоверенный контент содержит adversarial-инструкции.
- `internal/config/`, `internal/updatesnapshot/` — права на файлы (0600/0700), path-traversal проверки на snapshot ID и значениях конфига.

В `testdata/fixtures/` уже есть враждебные фикстуры `malicious-postinstall` и `escape-symlink`, используемые для проверки tracked-files-only sandboxing и отклонения путей — их стоит рассматривать как готовый exploit-полигон и пытаться расширить/сломать, а не просто доверять зелёным тестам.

Это задача на ревью кода + adversarial-тесты, а не на прогон недоверенных инсталляторов против реального хоста. Любой PoC — только внутри Docker test/lint-сервисов репозитория или через существующие fixture-based Go-тесты; никогда через реальный `vuelta package local update --apply` или `vuelta run` вне тестовых фикстур, и никогда с реальными сетевыми установками.

## Implementation Steps

1. Прочитать `app/README.md`, `app/PROJECT_MAP.md` и все файлы под `internal/localupdate/`, `internal/sandbox/`, `internal/egress/`, `internal/updater/`, `internal/deployworker/`, `internal/autofix/`, `internal/config/`, `internal/updatesnapshot/`.
2. Для каждого пути, касающегося хоста, выписать задокументированную гарантию (из README/PROJECT_MAP/комментариев кода) как проверяемое утверждение, затем попытаться сломать его чтением кода: точки инъекции, непроверенные пути, TOCTOU-окна, утечка env/credentials, баги прав доступа, обход прокси, дыры в верификации подписи.
3. Там, где предполагаемый обход правдоподобен, написать или расширить Go-тест в соответствующем `internal/*` пакете (или новую фикстуру под `testdata/fixtures/`), детерминированно и офлайн демонстрирующий проблему, запускаемый через `docker compose run --rm test`. Не трогать реальную файловую систему/сеть хоста вне песочницы теста.
4. Ранжировать находки по серьёзности (RCE/компрометация хоста > утечка credentials > sandbox escape > DoS/доступность > хардненинг-замечание) и отметить, эксплуатируется ли находка сегодня или только при неверной конфигурации (`--allow-scripts`, `--allow-project-config`).
5. Записать находки в `docs/backlog/bugs/` (один файл на подтверждённую эксплуатируемую находку, `type: bug`) с минимальным репро и предложенным фиксом; замечания только по хардненингу — прямо в отчёт, без завода как баг.
6. Составить итоговый отчёт (`docs/done/long/` этой задачи) со списком всех проверенных утверждений, статусом pass/fail и ссылками на заведённые баги.

## Definition Of Done

- [ ] Каждый путь из Context, касающийся хоста, прочитан, и его задокументированная гарантия явно сверена с реализацией.
- [ ] У каждой предполагаемой уязвимости есть либо воспроизводящий Go-тест (офлайн, через Docker), либо чёткое письменное обоснование, почему она не эксплуатируется.
- [ ] Подтверждённые эксплуатируемые находки заведены в `docs/backlog/bugs/` с серьёзностью и предложенным фиксом.
- [ ] Реальная файловая система/сеть хоста не затронута вне `docker compose run --rm test`/`lint` и существующих фикстур.
- [ ] Написан итоговый отчёт, покрывающий все проверенные утверждения, а не только упавшие.

## Related

- `app/README.md`, разделы "Runner isolation", "Direct local package mode", "Verified production deploys"
- `docs/done/short/13-07-26-app-fix-updater-command-isolation.md`
- `docs/done/short/13-07-26-app-init-c-safety.md`
- `docs/done/short/13-07-26-app-fix-compose-policy-boundaries.md`
- `docs/done/short/14-07-26-app-package-update-snapshots.md`
- `app/testdata/fixtures/projects/malicious-postinstall`, `app/testdata/fixtures/projects/escape-symlink`

---

## Итоговый отчёт (2026-07-14)

### Вердикт

Прочитаны все host-touching пути из Context и сверены их задокументированные
гарантии с реализацией. **Эксплуатируемых сегодня уязвимостей (RCE, утечка
credentials, sandbox escape, обход подписи, path traversal) не найдено** — код
на этих путях хорошо захарденен. Заведённых bug-файлов нет. Найдено несколько
defense-in-depth / хардненинг-замечаний (ни одно не эксплуатируется в текущей
конфигурации) и две correctness/availability-заметки. Добавлен один
регрессионный тест, закрывающий ранее непокрытую враждебную ветку sandbox.

Метод: adversarial code review каждой гарантии + прогон целевых тестов через
`docker compose run --rm test`. Реальная ФС/сеть хоста вне докера не затронута.

### Проверенные утверждения (pass/fail)

| # | Путь | Гарантия | Вердикт |
|---|---|---|---|
| C1 | localupdate | "never runs a shell" — только прямой argv | PASS |
| C2 | localupdate | менеджер только из system PATH, не изнутри проекта | PASS (см. H1) |
| C3 | localupdate | минимальное окружение без унаследованных credentials | PASS (см. H2) |
| C4 | localupdate | `--ignore-scripts` по умолчанию, `--allow-scripts` — явный opt-in | PASS (см. H3) |
| C5 | localupdate | backup+restore manifest/lock, post-factum root-allowlist | PASS (см. H4) |
| C6 | localupdate | `Detect` не ходит вверх и не следует симлинкам manifest/lock | PASS |
| C7 | sandbox | извлекаются только tracked regular files; `.git`/`.env*`/untracked/симлинки не входят | PASS (добавлен тест) |
| C8 | sandbox | враждебный tracked-член архива не создаёт симлинк и не выходит за каталог | PASS |
| C9 | sandbox | repoPath обязан быть каноничным, не симлинком | PASS |
| C10 | egress | fail-closed resolver, нет режима обхода, нет fallback на bridge | PASS |
| C11 | egress-proxy | allowlist: отклоняет IP-литералы (v4/v6), суффикс-матч заякорен по точке, пустой allowlist → fatal, редиректы/DNS rebinding не проходят | PASS (см. H5) |
| C12 | deployworker | SignedQueueSource: Ed25519 над re-marshaled candidate; verify == объект действия | PASS |
| C13 | deployworker | GitTagSource: origin + fingerprint + commit target + точное совпадение remote/local tag | PASS по логике (см. O2) |
| C14 | deployworker | manifest: content-address (sha256) → подпись Ed25519 → привязка полей к кандидату | PASS |
| C15 | deployworker | нет подмены digest/repository: repository из конфига, digest связан подписанным манифестом | PASS |
| C16 | deployworker | rollback: PreviousDigest до деплоя, только immutable RepoDigest, crash → rollback, ID 32-hex без traversal | PASS |
| C17 | autofix | нет Bash; недоверенный ввод через stdin, не argv; `--network none`, read-only, cap-drop, non-root, no-new-privileges | PASS |
| C18 | config | предупреждение о 0600; `KnownFields(true)`; docker_images.files без traversal/симлинков; ключи worker'а валидируются | PASS |
| C19 | updatesnapshot | только метаданные; 0700 dir / 0600 files; traversal по ID и file-значениям отклонён; `O_EXCL Link` | PASS |
| C20 | updater (run-path) | планово исполняются только имена/версии из снапшота в egress-restricted non-root контейнере | PASS структурно (см. H6) |

### Хардненинг-находки (не эксплуатируются сегодня)

Ранжирование по серьёзности: RCE/компрометация хоста > утечка credentials >
sandbox escape > DoS > хардненинг. Все находки ниже — уровень хардненинг/low,
кроме отмеченного.

- **H6 (updater, low — главный код-дефект).** `internal/updater/snapshot.go`:
  `candidatePartPattern = ^[A-Za-z0-9@._+/-]+$` допускает ведущий `-`, а
  `plannedArgs` подставляет `candidate.Name`/`Target` в `poetry update <name>`
  и `pnpm update <name@target>` **без разделителя `--`**. Кандидат с именем
  вида `--config`/`--registry` дал бы argument injection в пакетный менеджер.
  Не эксплуатируется сегодня: имена берутся из вывода сканера против
  allowlisted-реестров, а публичные реестры не допускают имён с ведущим `-`;
  исполнение — внутри захарденённого update-контейнера (non-root, egress-only,
  без host-mount). Несогласованность с `localupdate`, который явно отклоняет
  ведущий `-` (`validateSelection`) и использует `--`.
  **Фикс:** отклонять ведущий `-` в `validCandidate` и добавить `--` перед
  подставляемыми спецификациями (по образцу `localupdate.updateArgs`).
- **H2 (localupdate, low/medium — только shared-host).** `cleanEnvironment`
  ставит `HOME=os.TempDir()` (обычно world-доступный `/tmp`). На
  многопользовательском хосте сосед-co-tenant может заранее создать
  `/tmp/.npmrc` (или аналог), который менеджер прочитает как user-config и
  подменит registry/настройки; вместе с `--package-lock-only` это влияет на
  integrity-хэши в lock-файле. **Фикс:** делать одноразовый 0700 temp-HOME на
  каждый вызов вместо `os.TempDir()`.
- **H3 (localupdate, low).** `--allow-project-config` статует только sidecar-файлы
  (`.npmrc`, `poetry.toml`, ...), но не настройки реестров внутри самого
  манифеста (`pyproject.toml [[tool.poetry.source]]`, `package.json`
  `publishConfig`/`overrides`). Манифест — это управляемый файл, режим
  задокументирован как менее изолированный, но гейт "project config отклоняется
  по умолчанию" эти встроенные источники не покрывает.
- **H1 (localupdate, low).** `systemBinary` вызывает `EvalSymlinks` до проверки
  "внутри проекта", поэтому project-local симлинк на PATH, указывающий наружу,
  принимается. Требует, чтобы каталог проекта (напр. `node_modules/.bin`) стоял
  в PATH пользователя. **Фикс:** проверять "внутри проекта" и по результату
  `LookPath` до раскрытия симлинков.
- **H5 (egress-proxy, low).** CONNECT не ограничивает порт назначения на
  allowlisted-хосте (host в allowlist, порт любой). **Фикс:** allowlist портов
  (443/80) для CONNECT.
- **H4 (localupdate, informational — задокументировано).** Post-factum
  `onlyAllowedChanges` читает только корень (не рекурсивно) и пропускает `.env*`,
  поэтому запись в подкаталоги или дроп `.env` в корне не триггерит restore.
  Явно задокументировано как "detection and recovery, not a sandbox".

### Correctness / availability заметки (не security)

- **O1 (sandbox, fail-closed).** Любой *легитимный* tracked-симлинк приводит к
  ошибке `Prepare` (ветка `default` в `extract`). Безопасно (fail-closed), но
  репозитории, которые трекают симлинки, не могут пройти пайплайн. Заметка на
  будущее: если это ограничение будут "чинить", легко переоткрыть symlink-escape.
- **O2 (deployworker, fail-closed).** `GitTagSource.git` использует
  `cmd.Output()` (stdout), но GPG-статус (`VALIDSIG`) от `git verify-tag --raw`
  идёт в stderr → `trustedSignature` вероятно всегда false → все теги
  отклоняются. Это отказ, а не обход подписи (fail-closed), но делает режим
  `git_tag` нефункциональным. Требует отдельной проверки с реальным gpg и
  перехода на `CombinedOutput`/`StderrPipe`.

### Добавлено

- `app/internal/sandbox/sandbox_test.go` →
  `TestPrepareRejectsTrackedSymlinkArchiveMember`: коммитит tracked-симлинк,
  указывающий за пределы репозитория, и проверяет, что `Prepare` отклоняет
  архивный член-симлинк и не создаёт песочницу. Раньше suite покрывал только
  *untracked* симлинк. Проходит офлайн через `docker compose run --rm test`.

### Соответствие Definition Of Done

- [x] Каждый host-touching путь прочитан, гарантия сверена с реализацией (C1–C20).
- [x] У каждой предполагаемой проблемы есть тест (sandbox tracked-symlink) или
      письменное обоснование неэксплуатируемости (H1–H6, O1–O2).
- [x] Подтверждённых эксплуатируемых находок нет → bug-файлы не заводились.
- [x] Реальная ФС/сеть хоста вне докера не затронута.
- [x] Отчёт покрывает все проверенные утверждения, а не только упавшие.

[Short summary](../short/14-07-26-app-cli-host-security-audit.md)
