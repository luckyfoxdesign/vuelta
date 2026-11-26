---
type: done_long
status: done
project: app
created: 2026-11-26
campaign: server-maintenance
task_id: SM-08a
labels:
  - server-maintenance
area:
  - acceptance
  - security
  - distribution
related_code:
  - app/cmd/vuelta/scan_image.go
  - app/internal/vulnscan/built_image.go
  - app/internal/scancontainer/scancontainer.go
  - app/acceptance/
  - app/.github/workflows/vulnerability-scan.yml
related_docs:
  - docs/product/architecture/image-digest-scanning.md
  - docs/done/long/24-11-26-app-server-maintenance-image-digest-scanning.md
source:
  kind: discussion
---

**Commits:**
- app `39569c4` — "fix: configure database stand-ins with private image-scan configs"

# SM-08a — Живая registry-приёмка scan image и поставка CLI для worker

**Status:** done
**Completed:** 2026-11-26
**Last checked:** 2026-11-26

## Goal

Проверить новый `vuelta scan image` на реальных публичных образах по immutable
digest и передать SM-06c проверенный Linux CLI с SHA и checksum. Это следующий
шаг к обслуживанию приложений, работающих на `all-apps`: worker должен сканировать
точный опубликованный/работающий образ, а не считать проверку default branch
подтверждением безопасности production.

## Context

[SM-08](24-11-26-app-server-maintenance-image-digest-scanning.md)
закрыта: app commit `3552b37`, workspace docs commit `ec2ca5a`. Docker test/lint/build
прошли; проверены синтетические digest-pinned JSON-фикстуры и реальные права
временного cache-каталога рядом с вложенным DB volume. Полный запуск собранного
CLI → Trivy → публичный registry ещё не проводился. Версия с этой командой не
передана worker как проверенный опубликованный artifact.

Существующая Linux Engine acceptance-задача проверяет другие scan/fix-сценарии
и не заменяет приёмку новой команды. Контракт:
[image-digest-scanning](../../product/architecture/image-digest-scanning.md).

Потребитель — [SM-06c](../../../../maintenance-worker-workspace/docs/backlog/todo/server-maintenance/03-10-26-app-07-vulnerability-scan.md).
Readiness проектов — SM-07 в том же workspace; реальный деплой и rollback —
SM-09 в `traefik-apps`. Worker по существующему плану работает в GitHub Actions,
не имеет SSH/production-доступа и получает только разрешённые digest-метаданные.

## Non-goals

Не запускать обслуживание или деплой на `all-apps` в рамках приёмки сканера.
Не менять production, серверные secrets, firewall, SSH или TLS. Не внедрять
worker/расписание в Vuelta. Не читать ambient Docker credentials/config и не
добавлять private-registry credentials. Не объединять эту задачу с SM-06c,
SM-07 или массовым подключением проектов. Сборка приложения остаётся в его CI;
Vuelta получает готовый образ, а тестовые образы — только синтетические.

## Invariants

- Приёмка запускает собранный CLI с точного commit SHA, а не только parser или
  fake Command. Docker boundary и managed allowlisted egress остаются включены;
  scanner без Docker socket и host credential/config mounts.
- Используются публичные синтетические образы с записанными repository@sha256
  и platform. Образ с добавленной при сборке уязвимой зависимостью проверяет
  application layer; clean-образ содержит корректные OS и library inventories.
- Отсутствующая inventory, включая легитимный OS-only/scratch случай текущего
  контракта, даёт явный partial/error. Нельзя ослаблять coverage ради зелёной
  приёмки; изменение контракта требует объяснения и тестов.
- Ошибка registry, недоступный digest, неподдерживаемая platform и stale/missing
  vulnerability DB не дают clean success. Дату DB нельзя заменять временем скана.
- Различающиеся CI/production digest не подтверждают production; совпадение
  экспортированных метаданных не доказывает актуальное состояние сервера.
- В evidence записываются только разрешённые SHA/digest/platform, версия
  scanner, свежесть DB, exit/status/coverage, команды и безопасные findings.
  Никаких приватных registry contents, секретов, полных inspect или сырых логов.

## Change Budget

Не более 4 production-файлов `app/` плюс тесты/fixtures/docs, 0 новых
Go-зависимостей и 0 новых постоянных сервисов. Переиспользовать существующие CI,
acceptance и release/build механизмы. Обнаруженные проблемы вне бюджета вынести
в отдельные задачи, а непрошедший gate оставить явно незакрытым.

## Verification

```bash
cd app
docker compose run --rm test
docker compose run --rm lint
docker compose run --rm build
```

При изменении concurrent-кода также `docker compose run --rm race`. До запуска
записать точную команду новой real-engine/CI-приёмки, выбор digest fixtures и
способ получения artifact/checksum. Основная целевая приёмка — Linux/amd64
на CI runner или отдельном непроизводственном Docker Engine. Linux/arm64
проверять отдельно, если это целевая платформа; скан arm64-образа на amd64
не считать проверкой запуска arm64 CLI/Engine.

Проверить собранным CLI:

1. Уязвимость в application layer найдена и привязана к точному digest/platform;
   `--fail-on vulnerabilities` возвращает 5. Отдельно подтвердить OS coverage.
2. Clean-образ с обеими inventory возвращает 0, status=clean, свежую DB и пустые findings.
3. Другая целевая platform передаётся Trivy и подтверждается метаданными;
   недоступная комбинация digest/platform возвращает явную ошибку.
4. Недоступный digest, missing inventory, stale/missing DB дают ненулевой exit
   с failed/partial, а не clean. Для DB-error допустим управляемый acceptance
   stand-in; его результат не выдавать за живой registry/DB-прогон.
5. Одинаковые и разные CI/production identities сохраняются в JSON, mismatch
   не становится подтверждением работающей версии.
6. Контейнеры и временные ресурсы убираются при успехе, ошибке и timeout;
   существующие workloads/volumes не затрагиваются.

## Implementation Steps

1. Проверить существующий Linux workflow/acceptance harness и способ поставки
   CLI; выбрать минимальное расширение и записать команды/границы.
2. Подготовить воспроизводимые публичные synthetic-image fixtures по digest,
   проверить фактический формат отчёта закреплённой версии Trivy и полное
   покрытие application layer без обхода изоляции.
3. Выполнить приёмку собранного CLI, включая отрицательные сценарии; исправить
   воспроизведённые проблемы в бюджете и сохранить безопасные evidence.
4. Собрать/опубликовать через существующий механизм проверенный Linux artifact
   с checksum и точным source SHA; проверить скачивание и checksum независимо.
   Записать URL, SHA256, платформу, срок доступности и успешный CI run.
5. Передать SM-06c точную версию/контракт запуска и правила обработки
   failed/partial/mismatched digest. Реальные проекты подключаются после SM-07;
   выпуск на `all-apps` остаётся отдельным SM-09.

## Done When

- [x] Живой registry-прогон собранного Linux/amd64 CLI проверяет application-layer finding и clean inventory.
- [x] Platform, недоступный digest, incomplete metadata и DB-error сценарии проверены; граница живых и синтетических проверок записана.
- [x] CI/production mismatch сохраняется и не подтверждает production; JSON/exit-контракт проверен.
- [x] Verification проходит; cleanup подтверждён, production и секреты не использовались.
- [x] Проверенный artifact доступен потребителю: зафиксированы source SHA, download URL, SHA256, platform и CI evidence.
- [x] SM-06c получил конкретный контракт/ссылку на artifact; следующий шаг подключения проектов явно отделён от приёмки CLI.

## Execution record — 2026-11-26

- Approved plan: existing workflow extension, public synthetic fixtures, compiled
  Linux/amd64 CLI acceptance, checksum artifact and SM-06c handoff.
- Local Engine is Linux/aarch64 Docker Desktop 29.5.2; it is not native amd64
  acceptance. Docker commands use a new empty config and an explicit socket;
  ambient Docker config/credentials are not read.
- Initial Docker test/lint/build passed (`lint`: 0 issues).
- Existing published CI delivery fixes merged into the implementation branch;
  SM-08 source is preserved. Unrelated `app/chart.svg` is excluded.
- Fixture design: Alpine 3.24.4 index
  `sha256:f59abe656b692d901e184be3445e084786602108599d2a51d229c0f5a48c71bf`,
  actual lodash package contents 4.17.20 / 4.18.1 in an application layer,
  package tarballs SHA256-verified; linux/amd64 and linux/arm64 indices.
- Separate `db-stale` / `db-missing` scanner stand-ins test database rejection
  through the compiled CLI and Docker; they are not live Trivy/DB evidence.
- Before execution, exact CI commands (from `app/`):

  ```sh
  gh workflow run vulnerability-scan.yml --ref feat/image-scan-live-acceptance -f mode=publish-image-fixtures
  # Review/download image-fixture-digests/fixtures.json, then commit it.
  gh workflow run vulnerability-scan.yml --ref feat/image-scan-live-acceptance -f mode=image-acceptance
  # The Linux/amd64 job invokes:
  bash acceptance/image-smoke.sh "$PWD/bin/vuelta-linux-amd64" /var/run/docker.sock acceptance/image-fixtures/fixtures.json
  # Download accepted artifact independently, then:
  sha256sum -c vuelta-linux-amd64.sha256
  ```

- Publication uses only the dedicated GitHub Actions publishing job with its
  built-in token reference and separate Docker config. Acceptance receives no
  registry credentials. A new GHCR package must be Public for anonymous scans.
- Artifact mechanism: existing actions/upload-artifact pin, accepted Linux
  binary/checksum/buildinfo/source SHA plus separate safe evidence, retention
  30 days. Failed image acceptance cannot publish an accepted binary.
- Final results, immutable fixture identities, artifact metadata and handoff
  are recorded below and in `docs/product/architecture/image-scan-live-acceptance.md`.

### Verified progress

- Fixture publication succeeded:
  https://github.com/luckyfoxdesign/vuelta-cli/actions/runs/45869348354
  (source `d8debd26823509e6ae3ba35c19e7c78f497787a4`). Four digest identities
  are committed in `app/acceptance/image-fixtures/fixtures.json` (`b4b8c13`).
- Anonymous GHCR manifest access passed using an empty Docker config; no
  package visibility change or registry credentials were needed for acceptance.
- Pinned scanner reports Trivy 0.72.0 (direct version probe, network disabled).
- First dispatch exposed invalid job-level `runner.temp` expressions, fixed in
  `d8debd2`. First acceptance run `45869576362` passed test/lint, then stopped on
  VCS ownership during the standard Docker build. `452f9f4` trusts only the
  explicit `/src` build mount; local Compose validation/build now pass.
- Intermediate Linux/amd64 acceptance run (superseded by the successful final run):
  https://github.com/luckyfoxdesign/vuelta-cli/actions/runs/45869954591
  (source `452f9f4`).
- A supplemental local arm64 diagnostic exited 4 at endpoint bootstrap because
  its cached dev image lacked the Docker executable. This is not registry-scan
  evidence; refresh the dev image before repeating it.

### Final acceptance and delivery

- Successful native Linux/amd64 run:
  https://github.com/luckyfoxdesign/vuelta-cli/actions/runs/45872713839
  with source `39569c4fd455e9e9c7261a757ce986310f314161`.
- All 10 cases passed: vulnerable=5, clean=0, arm64 image=0, wrong platform=6,
  unavailable digest=6, OS-only partial=6, stale DB stand-in=6, missing DB
  stand-in=6, active scanner deadline=6, invalid input=2. Deadline evidence
  explicitly records `active_scanner_observed=true` and cleanup passes.
- Live positive scans detected OS/library inventories. Vulnerable application
  layer contains real installed lodash 4.17.20 declared as a devDependency;
  four findings are retained. Clean lodash 4.18.1 fixture returned no findings.
  Verified DB update timestamp: `2026-11-26T13:14:47.38824716Z`, max age 24h.
- The original full Alpine base also had OS findings. Final application fixtures
  remove the unused APK manager and its dependencies offline with scripts
  disabled, preserving matching actual OS files and APK inventories. No finding
  filters, coverage relaxation, privileged containers or QEMU were introduced.
- Reproduced production defect: pinned Trivy 0.72.0 image subcommand rejects
  `--include-dev-deps`. Fixed in `506c250`, while installed dev packages remain
  scanned and are covered by the live finding. Three production files changed:
  workflow, Compose build trust for `/src`, and `built_image.go`; 0 dependencies
  or new permanent services. Tests, fixtures, maps and docs are additional.
- Earlier image run `45871859989` passed all six live registry scenarios, then
  exposed private-config setup errors in the DB stand-in harness. Fixed correct
  `image_scan.image` selection and 0600 permissions; the accepted run validates
  the exact stand-in image and expected database error. No gate was bypassed.
- Final fixture publication:
  https://github.com/luckyfoxdesign/vuelta-cli/actions/runs/45872132620
  (source `829f22cb97eb61c9b151abb8b8ffe3f717943e36`). Immutable digests are in
  `app/acceptance/image-fixtures/fixtures.json` and the durable evidence doc.
- Linux artifact:
  https://github.com/luckyfoxdesign/vuelta-cli/actions/runs/45872713839/artifacts/15143581384
  (`vuelta-image-accepted-linux-amd64`), expires 2026-12-26 18:06:14 UTC.
  Binary SHA256:
  `3c3722b618d11db9f81c33838c65c4b3f1a59350b7c16251736558b439c0bb0a`.
- Safe reports/exits/timeout observation:
  https://github.com/luckyfoxdesign/vuelta-cli/actions/runs/45872713839/artifacts/15143576359
  (expires 2026-12-26 18:06:13 UTC). No machine config or stderr logs uploaded.
- Artifact independently downloaded; host `shasum -a 256 -c` returned OK.
  Docker Go inspection of the actual downloaded binary confirmed source SHA,
  `vcs.modified=false`, `CGO_ENABLED=0`, `GOOS=linux`, `GOARCH=amd64`.
- Local Docker test/lint/build passed after the Go/config changes, lint 0 issues;
  amd64 CI independently passed those checks. No concurrent Go changes, so race
  was not required. Local dev image was refreshed: subsequent supplementary
  arm64 Engine diagnostics confirmed clean=0 and stale DB rejection=6; they do
  not replace the native amd64 acceptance.
- Handoff appended to sibling SM-06c task
  `maintenance-worker-workspace/docs/backlog/todo/server-maintenance/03-10-26-app-07-vulnerability-scan.md`:
  exact artifact/source/checksum/expiry, install and invocation, no-close rules
  for failed/partial/mismatched identities, and SM-07/09/06d boundaries. Worker
  implementation remains todo; no production changes or server access occurred.
- Dangling local Docker images were pruned only with the permitted
  `docker image prune -f --filter "dangling=true"`; named volumes untouched by
  manual cleanup. The unrelated `app/chart.svg` remains untracked/uncommitted.
- Full standard scan/fix/real-engine workflow also passed on the same source:
  https://github.com/luckyfoxdesign/vuelta-cli/actions/runs/45872678202 .
  Its first attempt received a Docker Hub CDN 403 for the historical Alpine
  fixture; the retry passed without changing code, egress allowlist or gates.

## Related

- [Индекс server-maintenance](../../backlog/todo/server-maintenance/README.md).
- [SM-08 — реализация](24-11-26-app-server-maintenance-image-digest-scanning.md).
- [SM-07 — readiness](../../../../maintenance-worker-workspace/docs/backlog/todo/server-maintenance/24-11-26-app-server-maintenance-project-readiness.md).
- [SM-09 — deploy/rollback pilot](../../../../traefik-apps/docs/backlog/todo/server-maintenance/24-11-26-server-maintenance-deploy-rollback-pilot.md).

## Completion verification

- `docker compose run --rm lint` repeated on closure: 0 issues.
- No tracked app changes remained; source head `39569c4` is the accepted artifact revision.
- [Durable evidence and consumer contract](../../product/architecture/image-scan-live-acceptance.md).

[Short summary](../short/26-11-26-app-server-maintenance-image-scan-live-acceptance.md)
