---
type: idea
status: draft
project: app
created: 2026-07-18
area:
  - architecture
  - configuration
  - security
  - supply-chain
related_code:
  - app/internal/config
  - app/internal/toolchain
  - app/internal/configinit
  - app/cmd/vuelta
related_docs:
  - docs/product/architecture/app-boundaries-and-trust-model.md
  - docs/backlog/todo/19-07-26-app-phase1-2-adaptive-toolchain-resolution.md
  - docs/backlog/todo/17-07-26-app-phase1-3-self-contained-package-scanner-images.md
source:
  kind: discussion
---

# Add signed remote toolchain-profile catalog (`vuelta catalog sync`)

**Status:** rejected 2026-07-19, kept as an idea only.
**Why rejected:** конфиги/профили не распространяются — они локальны у
оператора, а профили резолвятся на лету из детекции
(`docs/product/architecture/app-boundaries-and-trust-model.md`). Без
распространения нечего подписывать и синхронизировать: вся trust-цепочка
ниже (подписи, anti-rollback, ротация ключей, каталог-репо) решает
проблему, которой при on-the-fly резолве не существует.

## Goal

Убрать зависимость от ручного хардкода curated-профилей в личном
`config.yaml`: профили (image digests, tool versions, capability markers)
публикуются как версионированный подписанный каталог в публичном Git-репо,
а CLI явной командой скачивает, криптографически проверяет и сохраняет его
локально. `scan`/`update` читают только локальную проверенную копию и
остаются полностью offline относительно каталога.

## Context

Сегодня `update.toolchain_profiles` заполняется вручную:
`config.example.yaml` содержит реальные arm64-digest'ы, которые надо
обновлять через `docker manifest inspect`, а
`17-07-26-app-phase1-3-self-contained-package-scanner-images.md` добавит минимум
шесть профилей с мультиплатформенными digest'ами. Каждое обновление image
или tool-версии сейчас означает правку конфига у каждого оператора.

Идея: сделать конфиги «пакетами». Публичный репозиторий (GitHub) хранит
каталог профилей; CLI, зная параметры проекта, подтягивает совместимый
профиль из каталога. Ключевой риск, который надо закрыть дизайном: GitHub —
это только транспорт, не источник доверия. Компрометация репозитория или
аккаунта не должна позволять подсунуть операторам вредоносный digest.

## Design

### Trust model

- Аутентичность каталога обеспечивается **detached-подписью** (ed25519 /
  minisign-формат), а не источником скачивания. Публичный ключ (или список
  ключей для ротации) **вкомпилирован в бинарь** vuelta.
- Digest-pinning образов остаётся вторым, независимым слоем: подпись
  защищает целостность каталога, digest — содержимое контейнера. Registry
  не может подменить image даже при валидном каталоге.
- Компрометация GitHub-репо даёт атакующему только DoS (каталог перестанет
  проходить проверку), но не подмену профилей. Компрометация ключа
  закрывается ротацией через новый релиз бинаря — для one-operator tool это
  осознанно проще, чем TUF-style key-manifest иерархия (см. Open Decision).

### Catalog format

Один файл `catalog.json` + `catalog.json.sig` в GitHub Release с immutable
tag:

- `schema_version` — формат каталога (совместим с
  `config.ToolchainProfileVersion`-профилями);
- `catalog_version` — монотонно растущий счётчик (anti-rollback);
- `generated`, `expires` — freshness-окно (stale каталог = warning,
  просроченный сильно — fail);
- `profiles[]` — те же поля, что `config.ToolchainProfile`: id, stack,
  package manager family/version, image digest **per platform**
  (linux/amd64 + linux/arm64), tool versions, non-root user, supported
  lock formats, capability markers для resolver'а из
  `17-07-26-app-toolchain-capability-profiles.md`.

### Client behavior

- Новая явная команда `vuelta catalog sync` (плюс `catalog show`,
  `catalog verify`). **`scan`/`update` никогда не ходят в сеть за
  каталогом** — trust boundary скан-пайплайна не расширяется.
- Скачивание: HTTPS только с configured origin (default — GitHub
  Releases), redirects off-origin запрещены, размер ответа жёстко ограничен
  — по образцу `internal/githubalerts`.
- Проверка перед сохранением, fail closed на каждом шаге: подпись →
  schema_version → `catalog_version` строго больше последнего сохранённого
  → `expires` → структурная валидация каждого профиля тем же
  `validateToolchainProfile`-путём, что и локальные.
- Хранение: проверенный каталог кладётся в
  `~/.config/vuelta/catalog/` content-addressed (файл + его hash + принятая
  версия). Невалидный новый каталог никогда не затирает последний
  проверенный.
- Резолв профилей: локальные `update.toolchain_profiles` из config.yaml
  имеют приоритет над каталогом (explicit operator override); workspace
  может ссылаться по `toolchain_profile: <id>` на профиль из каталога.
- Snapshot пин-ится к profile ID + catalog version + digest; `update`
  повторно резолвит и отклоняет drift — ровно контракт из
  `17-07-26-app-toolchain-capability-profiles.md`, источник профиля его не
  меняет.

### Publishing side (каталог-репо)

- Отдельный публичный репозиторий; CI собирает мультиплатформенные
  scanner images, резолвит digest'ы и генерирует `catalog.json`.
- Подпись выполняется офлайн-ключом оператора (не ключом в CI-секретах):
  подписание — ручной reviewed-шаг релиза, смыкается с
  `vuelta toolchain build` (его вывод — готовая запись каталога вместо
  записи в личный конфиг).

## Open Decision (resolve before implementing)

- Схема подписи: embedded minisign/ed25519 key (рекомендуется: офлайн-ключ,
  нет зависимости от третьих сторон) vs sigstore keyless (прозрачность, но
  доверие переезжает в GitHub OIDC — ровно то, от чего защищаемся).
- Нужен ли `expires` как hard fail или warning-only по умолчанию: hard fail
  защищает от freeze-атаки зеркалом, но ломает офлайн-использование
  старого каталога. Рекомендация: warning после `expires`, hard fail —
  конфигурируемый.
- Разрешать ли `catalog sync` в `vuelta-scheduler`-автоматике или оставить
  строго ручной операторской командой. Рекомендация: строго ручной —
  автоматический sync превращает компрометацию ключа в мгновенную RCE-цепочку
  без человека в цикле.

## Implementation Steps

1. Зафиксировать Open Decisions выше (architecture note в
   `docs/product/architecture/`).
2. Определить и заверсионировать формат `catalog.json`; переиспользовать
   `config.ToolchainProfile` и его валидацию, добавить per-platform digests.
3. Реализовать `internal/profilecatalog`: bounded HTTPS fetch (по образцу
   `githubalerts`), verify (signature, schema, anti-rollback, expiry),
   атомарное сохранение в state dir, чтение последней проверенной копии.
4. Вкомпилировать публичный ключ(и) с поддержкой списка для ротации;
   добавить процесс ротации в docs.
5. Добавить `vuelta catalog sync|show|verify`; `sync` печатает diff
   принятых изменений (added/updated/removed profiles) до сохранения.
6. Подключить каталог к profile resolver'у: merge-порядок
   `config.yaml overrides → catalog`, зафиксировать в snapshot источник и
   версию каталога.
7. Обновить `config init`/`config validate`/CLI help/runbook: свежий
   инсталл без ручных digest'ов — `catalog sync` → `config init` → `scan`.
8. Поднять каталог-репо: CI-генерация каталога, ручное офлайн-подписание,
   релизный процесс и его документация.

## Definition Of Done

- [ ] Свежая установка vuelta получает рабочие профили без единого
  digest'а, вписанного руками.
- [ ] Каталог с невалидной подписью, понижением `catalog_version`,
  превышением size limit или битой схемой отклоняется fail closed, а
  последняя проверенная копия остаётся рабочей.
- [ ] `scan`/`update` не делают сетевых запросов за каталогом; работают
  offline от локальной проверенной копии.
- [ ] Локальный override в `config.yaml` имеет приоритет над каталогом и
  это видно в `config validate`/diagnostics.
- [ ] Snapshot фиксирует источник и версию каталога; update отклоняет
  snapshot при catalog drift.
- [ ] Документирован процесс релиза каталога, ротации ключа и поведение
  при компрометации репозитория.
- [ ] `config.example.yaml` больше не является единственным источником
  реальных digest'ов (остаётся примером override-формата).

## Regression Tests

- Подпись неверным ключом, изменённый после подписи байт, откат
  `catalog_version`, просроченный `expires`, oversized ответ, off-origin
  redirect — всё отклоняется, локальная копия не тронута.
- Merge: одинаковый profile ID в config и каталоге → выигрывает config,
  с diagnostic.
- Snapshot, созданный на catalog vN, отклоняется update'ом после sync vN+1,
  если пин изменился.
- `scan`/`update` в среде без сети работают от локальной копии каталога.

## Related

- Profile resolver и snapshot-контракт:
  `17-07-26-app-toolchain-capability-profiles.md`
- Содержимое профилей (scanner images):
  `17-07-26-app-phase1-3-self-contained-package-scanner-images.md`
- Производство записей каталога:
  `17-07-26-app-toolchain-profile-build-command.md`,
  `17-07-26-app-toolchain-profile-suggest-command.md`
- Прецедент bounded HTTPS-клиента: `app/internal/githubalerts`
