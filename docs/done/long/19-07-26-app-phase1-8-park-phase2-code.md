---
type: done_long
status: done
project: app
created: 2026-07-19
area:
  - architecture
  - maintenance
related_code:
  - app/cmd/vuelta/main.go
  - app/cmd/vuelta/update.go
  - app/internal/deployworker
  - app/internal/tasks
  - app/internal/autofix
  - app/internal/localupdate
  - app/internal/gitops
  - app/internal/testrunner
related_docs:
  - docs/product/architecture/app-boundaries-and-trust-model.md
source:
  kind: discussion
---

**Commits:**
- app `7ff1078` — "feat: park deploy code in attic"
- app `41f0404` — "feat: park autofix code in attic"
- app `cca6024` — "feat: park local execution code in attic"

# Парковка кода фазы 2 в gitignored `app/attic/` вместо удаления

**Order:** фаза 1, шаг 8 — после стабилизации scan/config surface в шагах 2–7
и перед финальным Linux smoke; паркуется только код, доказанно не нужный новой
phase-1 цепочке.

## Goal

Код, не нужный для milestone «scan как часы», не удаляется, а переезжает в
`app/attic/` — каталог, добавленный в `app/.gitignore` и исключённый из
сборки. Рабочая копия остаётся на диске «вдруг пригодится», git-история
хранит всё удалённое, а собираемая поверхность бинаря сужается до
scan-пути + минимального замороженного update.

## Context

Решение о фазировании (`app-boundaries-and-trust-model.md`): фаза 1 — только
scan, update заморожен. Часть `internal/` при этом вообще не относится ни к
scan, ни к минимальному update и только увеличивает поверхность поддержки
(58 файлов, ~15k строк не-тестового кода на 28 пакетов).

Механика: `attic/` в корне app-репо, строка `attic/` в `app/.gitignore` и
локальный вложенный `attic/go.mod`, исключающий каталог из `go build ./...`;
перенос = `git rm` (файлы остаются в истории) + физическое перемещение копии
в attic. Пакет в attic не импортируется ниоткуда, поэтому
`go build ./...` его не видит. Возврат — обычный `git revert`/восстановление
из истории либо перенос из attic обратно.

## Inventory (кандидаты, по фактическим импортам на 2026-07-19)

| Пакет / код | Кто использует | Решение |
|---|---|---|
| `internal/deployworker` (~1000 LOC), `internal/tasks`, deploy-подкоманда в `cmd/vuelta/main.go` | только main.go + testfixture mocks | **припарковано**: пакеты и deploy fixture лежат в `attic/`; CLI и ключи конфигурации удалены |
| `internal/autofix` (`claude -p` при падении тестов) | только update.go | **припарковано**: runner, fixture и pipeline/config hook лежат в `attic/`/истории; update завершается обычной ошибкой verification |
| `internal/localupdate` + `--execution local` | scan.go, update.go | **припарковано** вместе с `internal/localexec`: CLI-флаг удалён; container-only adhoc detection/private-copy вынесены в `internal/adhoc` |
| `internal/gitops` | только pipeline (commit/push после update) | **замораживается на месте**: вырезание порвёт pipeline; паркуется в фазе 2, если переработается |
| `internal/testrunner` (~1000 LOC) | update.go | **замораживается на месте**: та же причина |
| `deploy/` (launchd/systemd примеры), `cmd/vuelta-scheduler` | автономная автоматизация | **замораживается на месте**: не мешает, не трогаем |
| curated-profile валидация в `internal/config`/`configinit` | scan/update | **оставлено и заморожено**: после adaptive resolution это валидация явных digest-pinned operator overrides, поэтому код не мёртв |

«Паркуется» = attic; «замораживается» = остаётся в сборке, но не
развивается. Инвентарь уточняется по ходу — решение по каждому пакету
записывается в эту таблицу.

## Implementation Steps

1. Добавить `attic/` в `app/.gitignore`, создать `app/attic/README.md`
   (локальный, вне git) с одной строкой: что это и как вернуть код.
2. Первый заход: deploy-цепочка — убрать deploy-подкоманду из `main.go`,
   переместить `internal/deployworker`, `internal/tasks` и их mocks в attic;
   `docker compose run --rm build` и `test` зелёные.
3. Второй заход: `internal/autofix` и его вызов из update.go (update
   остаётся рабочим, просто без autofix).
4. Третий заход: `internal/localupdate` + флаг `--execution local` из
   scan/update и связанные ветки `localexec`-резолвинга, если они больше
   нигде не используются.
5. После каждого захода: обновить `app/PROJECT_MAP.md`
   (`scripts/update-project-map.sh`), CLI help, `config.example.yaml` (если
   исчезают ключи конфига) и таблицу инвентаря выше.
6. Коммит на каждый заход отдельный, с пометкой в сообщении, что код
   перемещён в attic и восстановим из истории.

## Definition Of Done

- [x] `attic/` в `app/.gitignore`; git status чистый при наличии attic.
- [x] Deploy-цепочка, autofix и localupdate недоступны из CLI и не
  участвуют в сборке; их код лежит в attic.
- [x] `build`, `test`, `race`, `lint` зелёные после каждого захода.
- [x] `PROJECT_MAP.md` и help не упоминают припаркованные возможности.
- [x] Таблица инвентаря заполнена решением по каждому кандидату.

## Implementation Results

- `7ff1078` — `feat: park deploy code in attic`
- `41f0404` — `feat: park autofix code in attic`
- `cca6024` — `feat: park local execution code in attic`

## Regression Tests

- `go build ./...` не компилирует ничего из attic.
- CLI отвечает внятной ошибкой «unknown command/flag» на убранные
  подкоманды и флаги, а не паникой.
- Существующие scan-тесты не задевают припаркованные пакеты.

## Related

- Фазирование: `docs/product/architecture/app-boundaries-and-trust-model.md`

[Short summary](../short/19-07-26-app-phase1-8-park-phase2-code.md)
