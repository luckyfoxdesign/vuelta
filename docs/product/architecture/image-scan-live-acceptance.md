---
type: architecture
status: done
project: app
created: 2026-11-26
campaign: server-maintenance
related_code:
  - app/acceptance/image-smoke.sh
  - app/acceptance/image-fixtures/
  - app/.github/workflows/vulnerability-scan.yml
  - app/internal/vulnscan/built_image.go
  - app/compose.yml
---

# SM-08a — проверенный scan image и Linux CLI

Приёмка 2026-11-26 прошла на GitHub runner Ubuntu 24.04, Linux/amd64.
Запускался собранный CLI с managed allowlisted egress и обычной Docker
изоляцией scanner. Production, private registries и серверные secrets не
использовались. Все production/CI identities в тестах синтетические.

## Поставка для SM-06c

- Source SHA: `39569c4fd455e9e9c7261a757ce986310f314161`.
- Ветка: `feat/image-scan-live-acceptance` в `luckyfoxdesign/vuelta-cli`.
- [Успешный CI run](https://github.com/luckyfoxdesign/vuelta-cli/actions/runs/45872713839).
- [Linux/amd64 artifact](https://github.com/luckyfoxdesign/vuelta-cli/actions/runs/45872713839/artifacts/15143581384):
  `vuelta-image-accepted-linux-amd64`, binary `vuelta-linux-amd64`, checksum,
  Go buildinfo и `source-sha.txt`.
- SHA256 binary:
  `3c3722b618d11db9f81c33838c65c4b3f1a59350b7c16251736558b439c0bb0a`.
- Срок доступности: до **2026-12-26 18:06:14 UTC**, retention 30 дней.
- [Безопасные JSON evidence](https://github.com/luckyfoxdesign/vuelta-cli/actions/runs/45872713839/artifacts/15143576359),
  доступны до 2026-12-26 18:06:13 UTC.

Artifact независимо скачан после CI; `shasum -a 256 -c
vuelta-linux-amd64.sha256` вернул `OK`. Go buildinfo независимо прочитан из
скачанного binary Docker-инструментом: `GOOS=linux`, `GOARCH=amd64`,
`CGO_ENABLED=0`, `vcs.revision` равен source SHA выше, `vcs.modified=false`.
Linux binary на macOS не запускался.

Пример установки на Linux worker runner:

```sh
gh run download 45872713839 --repo luckyfoxdesign/vuelta-cli \
  --name vuelta-image-accepted-linux-amd64 --dir /tmp/vuelta-sm08a-cli
cd /tmp/vuelta-sm08a-cli
printf '%s  %s\n' \
  3c3722b618d11db9f81c33838c65c4b3f1a59350b7c16251736558b439c0bb0a \
  vuelta-linux-amd64 | sha256sum -c -
sha256sum -c vuelta-linux-amd64.sha256
test "$(cat source-sha.txt)" = 39569c4fd455e9e9c7261a757ce986310f314161
chmod u+x vuelta-linux-amd64
```

Download требует разрешённого GitHub Actions artifact access. Истечение срока,
ошибка download или checksum блокирует установку. Не подменять закреплённый
artifact произвольным latest build. Для постоянной поставки после expiration
нужен новый проверенный run или отдельный release с обновлённым контрактом.

## Публичные fixtures и воспроизведение

Все четыре образа находятся в одном публичном repository
`ghcr.io/luckyfoxdesign/vuelta-cli-scan-fixtures`. Immutable identities и source
fixture SHA `829f22cb97eb61c9b151abb8b8ffe3f717943e36` закреплены в
`app/acceptance/image-fixtures/fixtures.json` принятого source commit.
Их [публикация](https://github.com/luckyfoxdesign/vuelta-cli/actions/runs/45872132620)
прошла отдельным CI job; acceptance job registry credentials не получает.

| Fixture | sha256 digest |
|---|---|
| vulnerable | `548128652fa389337d92548d9719ae95b300f0622d93a9653d0cf05e9c520b48` |
| clean | `3f0c65bcaa9189ad046f8226f7fea59f9510815d9b9a7f6031085561c0d75634` |
| db_stale | `a5ca7b4d8f6cf2e77d92fd8bee2a67fbcc7fefa5a783a05556c16ce047e1a777` |
| db_missing | `be3b551fee3dd8282254073c8390d8ddb14c3693e474596663eb634f1d33cc51` |

Application fixtures содержат реальные package contents lodash 4.17.20 / 4.18.1,
проверенные SHA256 при сборке, и root manifest с `devDependencies`. Зависимость
добавляется собственным application layer. Минимальный Alpine 3.24.4 runtime
создан штатным offline `apk del --no-scripts apk-tools`: ненужный package manager
и его зависимости удалены вместе с записями в APK inventory. Остальные OS
files/inventory сохранены. Findings не фильтруются; отсутствие inventory
остаётся partial. Сборка обеих архитектур не выполняет target binaries,
installation scripts и не требует QEMU/privileged containers.

Из `app/` на непроизводственном Linux/amd64 Engine:

```sh
docker compose run --rm test
docker compose run --rm lint
docker compose run --rm build
bash acceptance/image-smoke.sh "$PWD/bin/vuelta-linux-amd64" \
  /var/run/docker.sock acceptance/image-fixtures/fixtures.json
```

В CI те же проверки и сборка stamped binary выполняются dispatch mode
`image-acceptance` существующего `vulnerability-scan.yml`. Artifact binary
загружается только после успешного harness. Evidence сохраняются и при ошибке,
без machine configs, credential files и stderr logs.

## Результаты

DB timestamp живых отчётов: **2026-11-26T13:14:47.38824716Z**; проверен возраст
не более 24 часов. Время скана не используется вместо DB timestamp.

| Сценарий | Exit | Проверенный результат |
|---|---:|---|
| Vulnerable application layer | 5 | findings, OS/library detected; 4 lodash findings, включая CVE-2021-23337; exact digest/platform сохранены |
| Clean amd64 | 0 | clean, OS/library detected, свежая DB, findings=[] |
| Arm64 image на amd64 runner | 0 | clean, обе inventories; artifact.platform=linux/arm64 |
| Amd64 child digest + arm64 platform | 6 | partial, image_metadata_incomplete_or_mismatched |
| Несуществующий digest | 6 | failed, image_scan_failed |
| Публичный OS-only Alpine | 6 | partial, OS detected / libraries missing_metadata; 11 OS findings сохранены |
| Stale DB scanner stand-in | 6 | failed, database_unavailable, DB timestamp отсутствует |
| Missing DB scanner stand-in | 6 | failed, database_unavailable, DB timestamp отсутствует |
| Активный scanner + deadline 5s | 6 | failed; active_scanner_observed=true; cleanup прошёл |
| Неверный schema_version | 2 | failed, invalid_image_input |

Первые шесть строк — живой registry/Trivy прогон. DB-error и timeout используют
явно обозначенные scanner stand-ins через compiled CLI и настоящий Docker;
они не выдаются за live Trivy/DB проверки. Invalid input проверяет CLI boundary.
Arm64-строка проверяет содержимое образа; Linux/arm64 CLI этим run не принят.

После каждого сценария совпали snapshots Vuelta lifecycle containers/images/
networks; существовавшие container IDs и volumes сохранены. Managed DB volumes
остаются штатным cache. Timeout наблюдал running scanner до deadline, затем
проверил отсутствие оставшихся временных ресурсов.

Vulnerable case сохраняет разные CI/production exports и `different`; clean
case сохраняет совпавшие identities и `matches_export`. Это сравнение
предоставленных metadata, а не подтверждение состояния production.

## Исправления и потребительский контракт

Production change budget: 3 файла — workflow, `app/compose.yml`,
`app/internal/vulnscan/built_image.go`; 0 новых Go-зависимостей и постоянных
сервисов. Исправлены неподдерживаемый image-subcommand flag
`--include-dev-deps` и Git VCS ownership только для build mount `/src`.
Установленная dev-зависимость проверена реальным finding. OS/library coverage,
DB freshness и изоляция сохранены. Test/lint/build прошли локально и на amd64 CI;
concurrent Go-код не менялся.

Также прошёл [полный стандартный scan/fix/real-engine CI](https://github.com/luckyfoxdesign/vuelta-cli/actions/runs/45872678202)
на том же source SHA. Первый attempt получил 403 при загрузке старого Alpine
из Docker Hub CDN; повторный job прошёл без изменения allowlist или кода.

SM-06c использует [JSON/exit-контракт](image-digest-scanning.md):

- Всегда сохранять JSON, включая nonzero exit. Exit 5 означает findings с
  `--fail-on vulnerabilities`; exit 6 означает failed/partial, а не clean.
- Закрывать image Issues только после полного успешного скана той же
  project/digest/platform identity. Unknown, failed, partial, ошибка загрузки
  binary или отсутствие report не закрывают Issues.
- `different` сохраняет обе identities; исправленный CI/default-branch digest
  не подтверждает работающий production digest. `matches_export` не является
  live attestation сервера.
- Repository allowlist задаётся доверенной worker policy, отдельно от metadata.
  Worker остаётся без SSH/production-доступа.
- Реальные проекты подключаются после SM-07; rollout/rollback остаётся SM-09,
  расписания и end-to-end pilot activation — SM-06d.
