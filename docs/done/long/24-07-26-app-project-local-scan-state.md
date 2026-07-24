**Commits:**
- app `db8a769` — "feat: store scan state in target project"

---
type: task
status: todo
project: app
created: 2026-07-24
area:
  - cli
  - scanning
  - updates
  - snapshots
  - security
related_code:
  - app/cmd/vuelta/scan.go
  - app/cmd/vuelta/scan_config.go
  - app/cmd/vuelta/update.go
  - app/cmd/vuelta-scheduler
  - app/internal/config/config.go
  - app/internal/configinit
  - app/internal/projectstate
  - app/internal/scheduler
  - app/internal/updatesnapshot
  - app/config.example.yaml
related_docs:
  - docs/runbook-local.md
  - docs/product/architecture/app-boundaries-and-trust-model.md
source:
  kind: discussion
---

# Store Scan Reports And Update Snapshots In The Target Project

**Status:** todo, not started

## Goal

Сделать локальное состояние Vuelta явной частью выбранного проекта:

```text
.vuelta.yaml                  # versioned project policy
.vuelta/
├── last-scan.md              # ignored human-readable report
└── snapshots/
    └── <SNAPSHOT_ID>.json    # ignored authoritative update plan
```

Убрать глобальное snapshot-хранилище. `scan` должен сохранять понятный отчёт и
snapshot внутри точного target root, а `update` должен сначала получить target
из текущей директории либо явного `--directory PATH`, после чего сам выбрать
актуальный snapshot только этого проекта.

## Product Contract

1. `.vuelta.yaml` остаётся версионируемой project policy и не попадает под
   ignore rule.
2. При первичном onboarding Vuelta добавляет в корневой `.gitignore` только
   anchored entry:

   ```gitignore
   /.vuelta/
   ```

3. Каждый завершившийся `scan` атомарно обновляет
   `.vuelta/last-scan.md` для человека.
4. Каждый готовый update plan сохраняется как
   `.vuelta/snapshots/<SNAPSHOT_ID>.json`.
5. Из target root update не требует ручного копирования snapshot ID:

   ```bash
   vuelta update
   ```

6. Из другой директории target задаётся явно:

   ```bash
   vuelta update --directory /absolute/path/to/project
   ```

7. CLI bounded-перечисляет snapshots только в выбранном
   `<target>/.vuelta/snapshots/`, детерминированно выбирает самый новый и
   показывает его ID, creation/expiry и candidates в update plan до
   confirmation.
8. Если самый новый snapshot expired, stale или invalid, update fail closed и
   предлагает новый scan; CLI не откатывается молча к более старому plan.
9. Явный `--snapshot ID` остаётся для automation, scheduler и ручного выбора
   конкретного plan. Он никогда не меняет target root.
10. CLI не ищет snapshots по parent directories, всем configured workspaces,
    домашнему каталогу или другим проектам.
11. `scan --directory PATH` печатает человеческую `update`-команду только с тем
    же canonical target path. Scan JSON сохраняет точный snapshot ID, чтобы
    scheduler мог зафиксировать one-snapshot-per-update contract.

## Human Scan Report

`last-scan.md` является только информационным представлением последнего
завершившегося scan и никогда не используется как authority для update.

Отчёт должен содержать:

- UTC timestamp и итоговый статус (`ready`, `read-only`, `partial`, `failed`);
- выбранный project и scan modes без утечки ненужных absolute host details;
- таблицу package/image candidates: manager, name, current, target, status;
- число и bounded list найденных vulnerabilities;
- warnings и blockers, включая причины отсутствия snapshot;
- snapshot ID, creation/expiry time и готовую next command, если snapshot создан;
- явную пометку, что update использует snapshot JSON, а не Markdown report.

Правила записи:

- Markdown-значения из внешних источников экранируются;
- raw subprocess output, environment, credentials, remote URLs с userinfo и
  секретные config values в отчёт не попадают;
- размер отчёта ограничен; большие vulnerability lists детерминированно
  усекаются с указанием полного count;
- один target получает один `last-scan.md`; `scan --all` пишет отдельный отчёт
  в каждый выбранный project root;
- report write failure не скрывает уже полученные findings, но возвращается
  как явный warning/error stage; unsafe `.vuelta` path fail closed до записи.

## Project Onboarding And `.gitignore`

Добавление `/.vuelta/` должно быть идемпотентным и безопасным:

- exact anchored rule не добавляется повторно;
- не использовать широкие patterns вроде `.vuelta*`, которые скроют
  `.vuelta.yaml`;
- сохранить существующие строки, комментарии, line endings и финальный newline;
- не читать parent `.gitignore`, global excludes или user Git config;
- отклонять symlink, non-regular и oversized `.gitignore`;
- изменения `.vuelta.yaml` и `.gitignore` публиковать атомарно настолько,
  насколько позволяет multi-file transaction, с явным восстановлением после
  частичного отказа;
- если onboarding изменил versioned `.vuelta.yaml` или `.gitignore`, CLI
  сообщает, что их нужно review/commit и что snapshot появится после чистого
  повторного scan;
- для существующих проектов без rule выполнить одноразовый idempotent
  onboarding и не менять `.gitignore` на последующих scans.

## Snapshot Storage And Security

`.vuelta/` становится private operational state:

- directory mode `0700`, snapshot/report files `0600`;
- каждый компонент пути проверяется без follow symlink;
- snapshot filename строится только из уже валидированного opaque ID;
- запись остаётся atomic, synced и no-replace;
- loader принимает только regular file с ожидаемым owner/mode, strict JSON
  schema и bounded size;
- project containers, scan input archives, sandboxes и Git archives не получают
  `.vuelta/`;
- snapshot по-прежнему не содержит source files, raw command output или
  configuration secrets;
- validation до environment/container work сохраняет TTL, origin/target,
  Git base revision, manifest/lock hashes, policy, verification, toolchain,
  scan gates и candidate admissibility;
- перемещение проекта, изменение target inputs или policy делает snapshot stale;
- update одного проекта не может загрузить snapshot другого проекта даже при
  ручном копировании файла.

Добавить bounded cleanup истёкших Vuelta-owned snapshots при scan. Удалять
только распознанные regular snapshot files внутри точного
`.vuelta/snapshots/`; unknown, malformed, symlink или special entries не
трогать и явно диагностировать.

## Target Resolution

Общий resolver для `scan` и `update` должен соблюдать точный выбор:

1. Если передан `--directory`, canonicalize только этот path.
2. Иначе использовать exact current working directory.
3. Не walk parent directories и не auto-discover соседние projects.
4. Загрузить project `.vuelta.yaml` только из выбранного root.
5. Для update bounded-перечислить snapshots только в выбранном
   `<root>/.vuelta/snapshots/`.
6. Без `--snapshot` выбрать newest snapshot по validated `created_at`; при
   одинаковом timestamp использовать стабильный ID tie-breaker.
7. С `--snapshot ID` открыть только exact validated filename из того же root.

`update` не должен доверять `adhoc_path` или `workspace.canonical_path` из
snapshot для первоначального выбора filesystem authority. Сначала выбирается
target root из CLI context, затем выбранный snapshot сверяется с ним.

Автовыбор latest plan является только UX-сокращением: CLI обязан показать
выбранный ID и полный update plan до подтверждения. `--yes` подтверждает именно
этот уже выбранный и отображённый snapshot. Automation не использует автовыбор
и передаёт ID из scan JSON через `--snapshot`.

## Configuration Migration

Глобальный `update.snapshot_state_dir` больше не нужен:

- удалить его из active config schema, validation и `config.example.yaml`;
- добавить в явный список retired fields для reviewed `vuelta config migrate`;
- не выполнять silent rewrite существующего machine config;
- не переносить и не удалять старые global snapshots автоматически;
- старые snapshot IDs завершаются понятной ошибкой с советом выполнить новый
  targeted `scan`;
- обновить snapshot format/version, если target-local binding нельзя безопасно
  выразить текущим format;
- не оставлять fallback read из global state directory.

Default snapshot TTL остаётся policy setting, если он продолжает быть полезен;
storage path перестаёт быть operator-configurable.

## Implementation Steps

1. Зафиксировать CLI contract и точную target-resolution matrix для
   cwd/`--directory`, registered/local/adhoc и scheduler flows.
2. Выделить hardened project-state path helper для `.vuelta/`, reports и
   snapshots: canonical target, no-symlink traversal, owner/mode/type checks,
   bounded reads, atomic writes и safe cleanup.
3. Расширить onboarding `.vuelta.yaml` идемпотентным exact update корневого
   `.gitignore`; покрыть existing/missing file, line endings, duplicates,
   symlinks, oversized files и partial write failures.
4. Перенести `updatesnapshot.Store` из config-selected global directory в
   exact target-local `.vuelta/snapshots/`. Сохранить strict ID/schema,
   validation-before-environment и atomic no-replace semantics.
5. Сделать `vuelta update` directory-oriented: exact cwd по умолчанию,
   `--directory PATH` извне, bounded deterministic latest-snapshot selection и
   optional `--snapshot ID` для exact plan. Запретить глобальный поиск и
   snapshot-controlled target discovery. Обновить help/examples/errors.
6. Передавать target directory через text/JSON scan results и
   `vuelta-scheduler`; human next command не требует ID, scheduler вызывает
   update с exact directory и `--snapshot ID`.
7. Реализовать bounded atomic Markdown report writer и вызывать его для
   success, read-only, partial и failed scan outcomes без изменения exit-code
   contract.
8. Удалить `snapshot_state_dir`, добавить reviewed config migration и
   actionable rejection старых global snapshot IDs.
9. Добавить безопасный bounded cleanup expired project-local snapshots.
10. Обновить `README.md`, `PROJECT_MAP.md`, local runbook и architecture docs.

## Definition Of Done

- [ ] `.vuelta.yaml` остаётся видимым Git и предназначен для review/commit.
- [ ] Onboarding идемпотентно добавляет только `/.vuelta/` в root `.gitignore`.
- [ ] Каждый завершившийся scan создаёт bounded
  `.vuelta/last-scan.md` с findings, blockers и snapshot status.
- [ ] Ready scan сохраняет authoritative snapshot только в
  `<target>/.vuelta/snapshots/<ID>.json`.
- [ ] Ни scan, ни update не читают и не создают global snapshot state.
- [ ] `update` из exact target root и `update --directory PATH` извне
  детерминированно выбирают newest snapshot только выбранного проекта.
- [ ] Выбранный snapshot ID, timestamps и candidates показываются до
  confirmation; invalid/stale/expired newest plan не приводит к silent
  fallback на старый.
- [ ] `--snapshot ID` выбирает exact project-local plan для
  automation/scheduler и не может перенаправить target.
- [ ] CLI не выполняет parent walk, configured-workspace sweep или global
  snapshot search.
- [ ] Scheduler передаёт target path явно и сохраняет one-snapshot-per-update
  contract.
- [ ] Snapshot/report state имеет `0700`/`0600`, no-symlink, bounded,
  atomic-write и strict-load guarantees.
- [ ] Project containers и archives никогда не получают `.vuelta/`.
- [ ] Cross-project snapshot copy, stale inputs, changed policy/verification,
  expired plan и malformed state fail closed до Docker/environment work.
- [ ] `snapshot_state_dir` проходит только через reviewed migration; silent
  fallback и автоматическое удаление global state отсутствуют.
- [ ] README/help/runbook/architecture описывают новый layout и target rules.
- [ ] `docker compose run --rm test`, `race` и `lint` проходят.

[Short summary](../short/24-07-26-app-project-local-scan-state.md)

## Regression Tests

- First scan creates `.vuelta.yaml`, exact `/.vuelta/` ignore entry and
  `last-scan.md`; it explains required commit/rerun when onboarding dirties Git.
- Existing exact ignore entry is unchanged; similarly named patterns do not
  accidentally hide `.vuelta.yaml` and do not create duplicate anchored rules.
- CRLF/LF, missing final newline, comments, empty/missing `.gitignore`,
  symlink, directory, special file and oversized file cases are deterministic.
- Scan from target cwd and `scan --directory PATH`, each with missing/existing
  `.vuelta.yaml`, create equivalent project-local state and correct next
  commands.
- Ready, read-only, partial, failed, no-candidate and vulnerability-only scans
  produce bounded escaped reports with no secret-bearing fields.
- `scan --all` writes one report/snapshot namespace per target without ID or
  output cross-contamination.
- Snapshot files cannot be overwritten, traversed by malformed ID, loaded
  through symlink, read from permissive/foreign directories or copied to a
  different target for update.
- `update` и `update --directory PATH` выбирают newest snapshot
  детерминированно; zero snapshots даёт actionable scan hint, а stale/expired
  newest snapshot fail closed без fallback.
- `update --directory PATH --snapshot ID` открывает exact plan только из
  указанного target; тот же ID из другого cwd/target не находится.
- Concurrent/newer scan не меняет plan scheduler update, потому что automation
  передаёт exact ID из своего scan JSON.
- Expired, stale, reconfigured, dirty/rebased and changed-input snapshots fail
  before Docker attestation or container execution.
- Scheduler consumes target directory from scan JSON and invokes each update
  with exact directory plus `--snapshot ID`.
- Existing config containing `snapshot_state_dir` is reported as migratable;
  migration removes only the retired field after review and never reads,
  moves, prints or deletes old snapshot contents.
- Cleanup removes only expired recognized regular snapshot files under the
  exact owned directory and preserves unknown/malformed/symlink entries.

## Migration Safety

- Do not combine project-local and global lookup during rollout: ambiguous
  dual-store resolution would let invocation context select the wrong plan.
- Existing global snapshots are deliberately invalidated and replaced by a
  fresh targeted scan; their short TTL makes transparent migration unnecessary.
- Onboarding writes are versioned changes and must be reviewable. Never append
  ignore rules through Git commands or consult global Git configuration.
- Report generation must not turn untrusted scanner text into Markdown links,
  HTML or unbounded output.
- Local state location does not weaken snapshot validation: directory locality
  is UX and ownership, not proof that the plan is current.

## Traceability

`24-07-26-app-project-local-scan-state` → versioned `.vuelta.yaml` plus ignored
`.vuelta/` → human scan report and target-local snapshots → explicit targeted
update with automatic local snapshot selection and no global state.
