---
type: done_long
status: done
project: app
created: 2026-07-19
area:
  - scanning
  - cli
  - diagnostics
related_code:
  - app/cmd/vuelta/scan.go
  - app/internal/scanner
  - app/internal/scaninput
  - app/internal/pipeline
  - app/internal/config
related_docs:
  - docs/product/architecture/app-boundaries-and-trust-model.md
  - docs/backlog/todo/19-07-26-app-phase1-2-adaptive-toolchain-resolution.md
source:
  kind: discussion
---

**Commits:**
- app `a487116` — "fix: make scan failures fail open"

# Fail-open аудит scan-пути: инвентаризация и разбор всех жёстких отказов

**Order:** фаза 1, шаг 1 — делается первым: дешёвые быстрые победы до
большой задачи резолвера.

## Goal

`vuelta scan -p project` перестаёт падать целиком из-за проверок, не
связанных с исполнением недоверенного кода. Каждый существующий жёсткий
отказ в scan-пути либо обоснован лакмус-тестом из architecture note, либо
превращён в per-workspace warning с частичным результатом.

## Context

Практика: неделя неудачных попыток просто отсканировать проект — каждый раз
о другую проверку. Scan read-only, ему почти нечего терять; текущая
реализация же наследует fail-closed поведение update-пути. Лакмус из
`app-boundaries-and-trust-model.md`: «если проверка сработает ложно,
сломается ли scan на честном проекте?» — если да, ей не место в scan-пути
как hard fail.

Держать в уме: hardening самого scanner-контейнера (`--read-only`,
`cap_drop`, egress) не ослабляется — fail-open касается *хостовых*
предусловий и валидаций, а не изоляции исполняемого контейнера.

## Audit Inventory

Единица инвентаря — различимое для оператора условие отказа. Внутренние
`return err`, которые только передают тот же отказ через несколько уровней,
объединены в одну строку. Проверены `cmd/vuelta/scan.go`, `scanner`,
`scaninput`, `toolchain`, read-only discovery в `updater`, `vulnscan`,
`githubalerts`, `scancontainer` и вызывавшийся scan-путём security gate из
`pipeline`.

| Путь / условие бывшего hard fail | Что реально защищает | Решение по лакмусу | Поведение после аудита |
|---|---|---|---|
| CLI: неизвестный flag, конфликт selectors, неверные `--only` / `--execution` / `--fail-on` | Однозначность самой команды | **keep fail-closed** | Total failure до выбора target; actionable usage hint |
| `config.Load`: файл отсутствует, YAML не декодируется | Без конфига неизвестны targets и scanner contract | **keep fail-closed** | Total failure `config_unreadable` |
| Полный `Config.Validate` и `validateVerificationPolicies` до scan: update images, allowlists, verification, notify, deploy, production worker | В основном будущую мутацию, не read-only scan | **→ warning** | Убрано из общего preflight; проверяется только перед snapshot, findings сохраняются как partial |
| Selector не называет target: неизвестный `--project`, пустой `--all`, cwd вне проекта, одинаковые имена | Невозможно однозначно определить область чтения | **keep fail-closed** | Total `target_invalid` с командой исправления |
| Один workspace не существует, не directory или не канонизируется | Только доступность конкретного target | **→ warning** | Failed result этого workspace; остальные targets продолжаются; JSON содержит warning |
| `--execution local` для registered workspace | Не даёт выполнить недоверенный package manager на host | **keep fail-closed** | Неверный режим отклоняется до исполнения |
| Docker endpoint отсутствует или daemon attestation не проходит | Граница исполнения недоверенного scanner-контейнера | **keep fail-closed** для Docker-stage | Packages/local-vuln stage получает warning; независимые GitHub alerts и другие targets продолжаются |
| Явный `--policy`: path/symlink/type/parse/read/hash и скрытый `allow_project_config` | Однозначность явно выбранной operator policy | **keep fail-closed** | Total `policy_invalid`; hint указывает на `--policy` |
| Неверный `--min-release-age` | Однозначность запрошенной политики | **keep fail-closed** | Total `invalid_invocation` с допустимыми форматами |
| Adhoc directory без единственного поддержанного manifest/lock pair | Нельзя определить даже независимые stage contracts | **→ warning** | Per-target preflight warning вместо общего generic failure |
| `scaninput.PackageContract` / `DependencyContract`: неизвестный stack/manager | Только одна packages/vulns stage | **→ warning** | Stage warning; другая stage и другие workspaces продолжаются |
| `scaninput.Build`: count/depth/size, canonical containment, regular file, owner/hardlink, secret-like name, credential-bearing reviewed config, TOCTOU | Ограничивает недоверенный input и ресурсы scanner | **keep fail-closed** для затронутой stage | Проверки сохранены; отказ локализован в stage warning |
| Git tracked/ignored, clean worktree, HEAD, remote и remote URL до read-only scan | Целостность update snapshot, не безопасность чтения | **→ warning** | Read-only stages принимают тот же allowlist без tracked precondition; строгая проверка остаётся перед snapshot |
| `toolchain.Resolve`: нет profile, mismatch runtime/manager/lock/platform, ambiguity, malformed metadata, unsupported Bun scanner | Совместимость конкретной packages stage | **→ warning** | Packages warning; vulns/alerts и другие workspaces продолжаются |
| Наличие `.npmrc`, `poetry.toml`, `pip.conf` и аналогов без `--allow-project-config` в container scan | Ничего: без opt-in файл не попадает в archive | **→ удалить** | Проверка удалена из container scan; config игнорируется. При opt-in остаются content/credential проверки |
| Те же manager configs при явном `--execution local` | Host manager запускается в live project root и сам прочитает config | **keep fail-closed** для local packages stage | Per-stage warning без исполнения manager; container scan и другие stages продолжаются |
| Egress proxy/network недоступен | Fail-closed сеть контейнера | **keep fail-closed** для container stage | Только использующая сеть stage получает warning; bypass не добавлен |
| `scancontainer.Request`: digest, network/proxy, tool env, non-root uid:gid, platform, limits | Изоляцию исполняемого недоверенного кода | **keep fail-closed** | Все проверки и Docker flags сохранены; отказ — stage warning |
| Loader/archive lifecycle: create/copy/commit/remove, invalid image ID, final create/start, cleanup | Не даёт стартовать scanner с непроверенным input и не теряет cleanup errors | **keep fail-closed** | Затронутая stage прекращается; остальные stages продолжаются |
| Scanner archive: tar metadata/path/duplicates/type/size/empty | Целостность единственного input, переданного контейнеру | **keep fail-closed** | Проверки сохранены без host mount fallback |
| Trivy/OSV output limit, command exit, malformed/incomplete JSON | Недоверенный subprocess/registry output | **keep fail-closed** для vuln stage | Bounded/redacted diagnostic в warning; packages продолжает работу |
| Vulnerability policy отсутствует после validation, не парсится, exception неполный/expired | Корректность фильтра findings | **→ warning** | Vuln stage partial; packages/alerts продолжаются |
| Scanner DB timestamp отсутствует/invalid/future/stale | Не выдавать заведомо недостоверный CVE result | **→ warning** | Vuln stage partial, а не остановка packages |
| GitHub URL/token-env/remote/auth/API/redirect/pagination/response limit/incomplete alert | Корректность optional external alerts | **→ warning** | Отдельная `alerts` stage; packages и image vuln stage независимы |
| Discovery resolver: отсутствует pinned legacy image/tool или profile scanner несовместим | Доступность packages scanner | **→ warning** | Per-workspace packages warning |
| Package scanner command: egress/Docker failure, output limit, unexpected exit | Только результат packages stage | **→ warning** | Safe diagnostic; vulns/alerts сохраняются |
| Package JSON/candidate validation: no JSON, malformed record, invalid name/version | Недоверенный registry/tool output не попадает в snapshot | **keep fail-closed** для packages stage | Packages warning; другие stages не скрываются |
| Docker manifest input отсутствует или registry digest не резолвится | Корректность Docker candidate | **→ warning** | Packages stage partial; dependency vulnerabilities сохраняются |
| Profile не умеет `min_release_age` | Совместимость optional scan filter | **→ warning** | Discovery запускается без фильтра; candidates помечаются `unverified release age`, snapshot/update остаются strict |
| Release age конкретного candidate нельзя подтвердить | Качество candidate metadata | **→ warning** | Уже было warning; scan продолжает и JSON фиксирует unverified state |
| Verification `scan_only` | Запрещает update, но не scan | **→ warning** | Findings выдаются; snapshot skipped; update остаётся disabled |
| Snapshot readiness: полный update/config/verification contract невалиден | Возможность безопасно применить будущую мутацию | **→ warning** | Только snapshot stage partial; scan findings не теряются |
| Snapshot identity: dirty/untracked, HEAD/remote error, tracked input mismatch, input drift | Целостность reviewed snapshot | **keep fail-closed** для snapshot | Snapshot не создаётся; результат scan становится partial с actionable hint |
| Snapshot hash/constructor/state-dir/save | Целостность и сохранность update handoff | **keep fail-closed** для snapshot | Findings сохраняются, snapshot stage warning |
| JSON/human output write failure | Нельзя надёжно передать результат вызывающей стороне | **keep fail-closed** | Total output failure |
| `--fail-on vulnerabilities` | Явный CI policy, не ошибка scan | **keep отдельный outcome** | Exit `5`, если нет более приоритетного partial/total outcome |
| `pipeline.DefaultSecurityGate` post-check и updater recheck | Исполняются в update и защищают мутацию | **keep fail-closed** | Scan больше не связывает independent sources этим gate; update-код не менялся |

### Exit-code contract

- `0` — все targets завершили запрошенные stages без ошибок;
- `1` — total failure: ни один target/stage не дал полезного результата;
- `5` — успешный scan нашёл vulnerabilities при явном `--fail-on vulnerabilities`;
- `6` — partial: хотя бы один workspace/stage дал warning, но есть полезный
  результат другого workspace или независимой stage.

`vuelta-scheduler` распознаёт `6` как валидный scan outcome и применяет к
нему существующую `failure-policy`, не объявляя JSON неизвестным.

### Audit totals

- 16 классов прежнего command/target hard fail переведены в явные
  per-workspace/per-stage warnings;
- 1 лишняя проверка удалена из container scan: наличие неиспользуемого
  manager config без opt-in;
- 11 классов input/container/snapshot проверок сохранены fail-closed внутри
  своей stage, но больше не скрывают результат независимых stages/targets;
- total failure остаётся только там, где scan нельзя однозначно начать или
  сообщить: invalid invocation, unreadable config, отсутствующий/неоднозначный
  target, invalid explicit policy и output failure.

## Verification Results

### Automated

- `docker compose run --rm test` — green, все Go packages;
- `docker compose run --rm lint` — `0 issues`;
- regression: unsupported/broken workspace не останавливает supported;
- regression: vuln failure, GitHub alerts failure и packages failure не
  скрывают результаты друг друга;
- regression: Docker unavailable не мешает independent GitHub alerts;
- `internal/scancontainer` hardening lifecycle/flags tests — green;
- scheduler принимает scan exit `6` и сохраняет прежнюю failure policy.

### Real projects, 2026-07-19

Первый запуск через установленный default config дал обоснованный total
`config_unreadable`: локальный config использует legacy-поля старой схемы
(`vuln_scan.enabled/tool`, `github_advisories.enabled`, workspace `test`).
Файл не читался вручную и не изменялся. Для проверки scan-пути использован
временный `0600` config на базе `app/config.example.yaml`, с read-only
attestation текущего Docker daemon и без project vulnerability policy.

| Project | Result | Полезный результат | Partial warning |
|---|---|---|---|
| `dev/donutsvg` | `partial`, exit `6` | vuln succeeded, 2 findings | packages: `permission`, exit `126`, `ncu: Permission denied` |
| `dev/sudoku/sudokuapp` | `partial`, exit `6` | vuln succeeded, 33 findings | packages: `permission`, exit `126`, `ncu: Permission denied` |
| `dev/luckyfox.design` | `partial`, exit `6` | vuln succeeded, 56 findings | packages: `permission`, exit `126`, `ncu: Permission denied` |

Одинаковый packages warning относится к следующей задаче self-contained
scanner images: legacy `node` image пытается on-demand запустить `ncu`, но
read-only container не даёт выполнить установленный во временный слой файл.
Текущая задача не чинит scanner image; она доказала, что этот gap больше не
скрывает CVE result и диагностируется без generic отказа.

## Implementation Steps

1. Составить инвентарь: пройти путь `scan` (`cmd/vuelta/scan.go` →
   `scanner` → `scaninput` → `toolchain` → `pipeline`/`updater` discovery →
   `scancontainer` → `vulnscan`) и выписать в этот док таблицей каждый
   early-return/fatal: условие, сообщение, что реально защищает.
2. Классифицировать каждый пункт по лакмусу:
   - **keep fail-closed** — защищает исполнение недоверенного кода или
     целостность snapshot (например, hardening контейнера);
   - **→ warning** — предусловие среды/конфига, ложный отказ ломает честный
     scan (например, отсутствие профиля, несовпадение минорной версии,
     недоступный опциональный сервис);
   - **→ удалить** — проверка защищает от угрозы вне модели (недоверие
     собственному конфигу оператора).
3. Реализовать per-workspace изоляцию отказов: ошибка одного workspace или
   одной stage (packages/vulns/alerts) даёт warning в summary и `--json`,
   остальное продолжается. Ввести единый exit-code контракт:
   `0` — чисто, отдельный код — partial, отличимый от полного провала.
4. Переписать сообщения оставшихся отказов как actionable: что обнаружено,
   какое требование не выполнено, какая правка конфига/окружения чинит.
5. Прогнать результат на 2–3 реальных проектах (включая тот, что не
   сканировался неделю) и зафиксировать в доке: сколько hard fail стало
   warning, что осталось и почему.

## Definition Of Done

- [x] В доке — полная таблица бывших hard fail scan-пути с решением по
  каждому (keep / warning / removed) и обоснованием по лакмусу.
- [x] Ни один отказ, классифицированный как warning, не прерывает scan
  других workspaces или других stages.
- [x] Exit code различает clean / partial / total failure; `--json` содержит
  per-workspace warnings.
- [x] Реальный проблемный проект сканируется: либо полный результат, либо
  partial с внятным warning — но не generic отказ.
- [x] Hardening scanner-контейнера не ослаблен (существующие тесты изоляции
  зелёные).

## Regression Tests

- Workspace с неподдерживаемым стеком + workspace с поддерживаемым: второй
  сканируется, первый в warnings, exit code = partial.
- Недоступный опциональный сервис (например, GitHub alerts) не валит
  packages-стадию.
- Проверки, оставленные fail-closed, по-прежнему падают на своих кейсах.

## Related

- Лакмус и асимметрия: `docs/product/architecture/app-boundaries-and-trust-model.md`
- Профили (шаг 2 фазы): `19-07-26-app-phase1-2-adaptive-toolchain-resolution.md`

[Short summary](../short/19-07-26-app-phase1-1-scan-failopen-audit.md)
