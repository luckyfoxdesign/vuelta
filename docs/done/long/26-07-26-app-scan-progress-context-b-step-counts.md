**Commits:**
- app `5456b13` — "feat: show scan step counters"

---
type: task
status: todo
project: app
created: 2026-07-26
area:
  - cli
  - ux
  - architecture
related_code:
  - app/cmd/vuelta/scan.go
  - app/cmd/vuelta/spinner.go
  - app/internal/vulnscan/vulnscan.go
  - app/internal/updater/snapshot.go
  - app/internal/updater/updater.go
  - app/internal/toolchain
related_docs:
  - docs/done/long/25-07-26-app-scan-progress-indicator.md
  - docs/backlog/todo/26-07-26-app-scan-progress-context-a-preflight-header.md
source:
  kind: discussion
---

# Scan Step Counters (k Of N) Through A Progress Callback

**Status:** todo, not started
**Depends on:** `26-07-26-app-scan-progress-context-a-preflight-header`

## Goal

Показывать во время скана не только название стадии, но и позицию внутри неё: `Images 2/3: python:3.12 (linux/amd64)`, `Packages 1/2: npm`. Для этого протянуть узкий progress-колбэк из CLI в `internal/vulnscan` и `internal/updater`, не создавая зависимости `internal/*` от CLI.

Часть B из пары задач. Шапка со стеками и elapsed — в задаче A.

## Context

`docs/done/short/25-07-26-app-scan-progress-indicator.md` зафиксировал: «confirmed no stage exposes a known step count (Docker exec output is fully buffered, not streamed)». Вывод верен только про **stdout инструмента** — он действительно буферизован, и процентов *внутри* одного вызова trivy не получить. Но счётчики шагов известны **до** запуска шагов, из структур данных, а не из вывода:

| Место | Что известно заранее |
|---|---|
| `internal/vulnscan/vulnscan.go:286` (`scanImages`) | `len(intents) × len(imagePlatforms(...))` — точное число вызовов trivy |
| `internal/updater/snapshot.go:216` (`combinedScanner.ScanReport`) | число под-сканеров и их `Kind` (например npm + docker) |
| `internal/toolchain` (`Prepare`) | уже принимает `func(message string)` и вызывается из `scan.go:614` |

`toolchain.Prepare` — готовый образец нужной формы: пакет принимает функцию, ничего не знает о спиннере. Его надо повторить для двух оставшихся стадий, добавив к сообщению позицию и общее число.

Ограничение, которое остаётся: один вызов trivy по образу может идти минуты, и внутри него прогресса не будет. Это ожидаемо — elapsed из задачи A закрывает именно этот интервал.

## Architecture Constraints

1. `*scanProgress` и любые типы из `cmd/vuelta` не должны попасть в `internal/*`. Пакеты принимают только функцию.
2. Тип колбэка объявляется в потребляющем пакете (`vulnscan.ProgressFunc`, `updater.ProgressFunc`), а не в общем «utils»-пакете. Общий пакет ради одного `func` — лишняя связность.
3. `nil`-колбэк — валидное значение и полный no-op. Non-tty, `--json` и библиотечные вызовы не должны платить за прогресс ничем.
4. Колбэк вызывается синхронно из той же горутины, что выполняет стадию. Он не должен блокировать: реализация в CLI только обновляет строку под мьютексом.
5. Прогресс — исключительно наблюдаемость. Ничего из него не попадает в `scanResult`, snapshot, JSON-конверт или коды выхода.

## Implementation Steps

1. Добавить `scanProgress.update(message string)` в `spinner.go`: менять подпись текущей фазы без остановки и перезапуска горутины. Сейчас каждый `start` создаёт новую горутину и новые каналы (`spinner.go:52-56`) — вызывать его на каждом шаге нельзя, будет мигание и лишние горутины. Доступ к текущему `message` защитить мьютексом, так как рисует его горутина спиннера, а меняет — горутина стадии. В неанимированном режиме `update` печатает обычную строку.
2. `internal/vulnscan`: добавить `ProgressFunc` и способ его передать (опция конструктора рядом с `NewReadOnlyScanner`/`NewAdhocScanner`, `vulnscan.go:119-129`), не меняя существующие сигнатуры `Scan`/`ScanImages` для текущих вызывающих.
3. В `scanImages` (`vulnscan.go:286`) посчитать `total = len(intents) * len(platforms)` до цикла и сообщать перед каждым вызовом trivy: индекс, общее число, `intent.Reference`, платформу. Отдельно отметить фазу сборки входа (`scaninput.Build`, `vulnscan.go:296`) — на больших репозиториях она заметна.
4. В `scanDependencies` (`vulnscan.go:239`) сообщить одну фазу с именем инструмента (`trivy fs` / `osv-scanner`); шагов внутри нет, но разделение «зависимости» и «образы» само по себе снимает неоднозначность текущей единственной подписи.
5. `internal/updater`: добавить `Progress` в `CandidateScannerOptions` (`ResolveCandidateScannerWithOptions`, используется из `scan.go:1210`). В `combinedScanner.ScanReport` (`snapshot.go:216`) сообщать `i+1 / len(s)` и `Kind` текущего под-сканера.
6. `cmd/vuelta/scan.go`: собрать адаптеры `func(detail string, done, total int)` → `progress.update(...)` и передать их в обе стадии. При `--all` сохранить префикс проекта из задачи A, чтобы `2/3` не путалось с номером проекта.
7. Формат подписи держать одинаковым для обеих стадий, чтобы глазу не приходилось переучиваться: `<Стадия> <k>/<N>: <деталь>`.

## Definition Of Done

- [ ] Во время скана образов видно позицию и конкретный образ с платформой; число шагов совпадает с числом фактических вызовов trivy.
- [ ] Во время package-скана видно, какой под-сканер выполняется и сколько их всего.
- [ ] Ни один пакет из `internal/*` не импортирует `cmd/vuelta` и не знает о спиннере; передаётся только функция.
- [ ] `nil`-колбэк безопасен и не вызывает аллокаций/форматирования на горячем пути.
- [ ] `--json` вывод не изменился ни одним байтом относительно текущего; прогресс не попадает в `scanResult` и snapshot.
- [ ] Подписи фаз обновляются без перезапуска горутины спиннера и без мигания.
- [ ] `docker compose run --rm race` — чисто; гонка между обновлением подписи и её отрисовкой исключена.
- [ ] `docker compose run --rm lint`, `test` — чисто.

## Regression Tests

- `vulnscan`: фейковый `Command` + колбэк-шпион — последовательность вызовов совпадает с `intents × platforms` по порядку и по общему числу; при `len(intents) == 0` колбэк шага не вызывается.
- `vulnscan`/`updater` с `nil`-колбэком: поведение и результаты идентичны текущим (существующие тесты должны пройти без правок сигнатур вызова).
- `combinedScanner`: колбэк получает `1/2` и `2/2` с корректными `Kind`, включая случай единственного под-сканера.
- `spinner_test.go`: `update` между `start` и `stop` меняет подпись, не плодит горутин и не оставляет мусора в строке; неанимированный режим печатает по строке на обновление.
- Race-тест: конкурентные `update` и отрисовка под `-race`.
- Golden-тесты `--json` и non-tty подтверждают неизменность машинного контракта.

## Related

- Предшественник: `docs/backlog/todo/26-07-26-app-scan-progress-context-a-preflight-header.md`
- Корректирует вывод: `docs/done/long/25-07-26-app-scan-progress-indicator.md` («no known step count» — верно только про буферизованный stdout инструмента)

[Short summary](../short/26-07-26-app-scan-progress-context-b-step-counts.md)
