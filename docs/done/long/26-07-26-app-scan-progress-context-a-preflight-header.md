**Commits:**
- app `d373f8f` — "feat: show scan preflight context"

---
type: task
status: todo
project: app
created: 2026-07-26
area:
  - cli
  - ux
related_code:
  - app/cmd/vuelta/scan.go
  - app/cmd/vuelta/scan_config.go
  - app/cmd/vuelta/spinner.go
  - app/cmd/vuelta/scan_test.go
  - app/cmd/vuelta/spinner_test.go
  - app/internal/configinit/init.go
related_docs:
  - docs/done/long/25-07-26-app-scan-progress-indicator.md
  - docs/done/long/25-07-26-app-stack-resolution-ux.md
  - docs/done/long/25-07-26-app-verbose-output-structure.md
source:
  kind: discussion
---

# Scan Preflight Header And Elapsed Time

**Status:** todo, not started

## Goal

Показать пользователю контекст скана **до** запуска долгих стадий: какой проект сканируется, какие стеки обнаружены, какой выбран и откуда, каким инструментом. Плюс добавить elapsed-таймер в спиннер, чтобы длинная стадия не читалась как зависание.

Часть A из пары задач. Здесь — только то, что доступно на уровне `cmd/vuelta` без изменения API `internal/*`. Пошаговые счётчики `k/N` — в задаче B (`26-07-26-app-scan-progress-context-b-step-counts`).

## Context

Наблюдение из реального запуска: `vuelta scan -d <project>` показывает единственную строку `⠼ Scanning for vulnerabilities...` и больше ничего — непонятно, какой стек выбран и что происходит.

Найденные причины:

1. **Шапка печатается после скана, а не до.** `executeScan` выводит `Using project config: ...` и `Scanning <path>...` в `app/cmd/vuelta/scan.go:281-288` — уже после цикла `scanOneTarget` (`scan.go:253-255`). То есть строка «Scanning ...» появляется в момент, когда сканирование закончилось. Это самостоятельный дефект порядка вывода, а не только недостаток информации.
2. **Список обнаруженных стеков уже вычисляется и выбрасывается.** `configinit.Detect(root)` вызывается на каждом скане: при первом онбординге (`scan_config.go:95`) и при drift-проверке уже онбординженного проекта (`detectStackDrift`, `scan_config.go:179`). `discovery.Stacks` используется только для текста ошибки/варнинга и дальше не доходит. Печатать нечего вычислять заново.
3. **Выбранный стек уже персистится** в `.vuelta.yaml` (`workspace.stack`, `workspace.package_manager`) и доступен как `cfg.Workspaces[0]`.
4. **Спиннер не показывает время.** `scanProgress` (`spinner.go:47-73`) тикает каждые 100 мс, но рисует только кадр и статичный текст.

Гейт анимации `scanProgressEligible` (`spinner.go:32`) уже корректен: tty + `!--no-color` + `!--json` + `NO_COLOR` unset + `TERM != dumb`. Новая шапка должна уважать те же границы и не ломать `--json` и non-tty контракты, зафиксированные в `scan_test.go`.

## Implementation Steps

1. Расширить `detectStackDrift` (`scan_config.go:178`), чтобы она возвращала уже полученный `discovery.Stacks` наружу, а не только строку-варнинг. `configinit.Detect` за один скан должен вызываться ровно один раз.
2. Добавить в `scanConfigSelection` (`scan_config.go:16`) поле `DetectedStacks []string` с `json:"detected_stacks,omitempty"`. Заполнять его на обеих ветках — и при `created`, и при `reused`. Это аддитивное поле в объекте `config` JSON-конверта; существующие ключи не трогать.
3. Перенести человекочитаемую шапку из `scan.go:281-288` **до** цикла `scanOneTarget`. Печатать в stderr (stdout остаётся каналом отчёта), только когда `!options.jsonOutput`. Форма:

   ```text
   Project:  landing (/Users/.../donotremindme/landing)
   Config:   .vuelta.yaml (reused)
   Detected: docker, node
   Selected: node/npm
   ```

   Строку `Detected:` печатать всегда, даже когда обнаружен ровно один стек — молчание здесь и есть исходная жалоба. Когда обнаруженное расходится с выбранным, это уже покрыто drift-варнингом; дублировать его в шапке не нужно.
4. Обогатить существующие подписи фаз тем, что уже известно на месте вызова, без захода в `internal/*`: имя инструмента из `cfg.VulnScan.DependencySource` (`Scanning dependencies with trivy...` вместо `Scanning for vulnerabilities...`) и имя менеджера из `identityWorkspace.PackageManager` (`Scanning npm packages for updates...`). Вызовы — `scan.go:722, 740, 792`.
5. Добавить elapsed в `scanProgress`: запоминать `time.Now()` в `start`, дорисовывать `— 47s` в кадре. Показывать таймер не сразу, а после порога (~3 с), чтобы короткие фазы не мигали числом. Формат не должен «прыгать» по ширине сильнее, чем на символ.
6. При `--all` префиксовать подпись фазы проектом: `[2/5 landing] Scanning npm packages...`, чтобы было видно, на каком из целевых проектов идёт работа.

## Definition Of Done

- [ ] До первого долгого шага пользователь видит проект, путь, обнаруженные стеки, выбранный стек/менеджер и источник конфига.
- [ ] `Scanning <path>...` больше не печатается после завершения скана; порядок вывода соответствует порядку работы.
- [ ] `configinit.Detect` вызывается не более одного раза за скан.
- [ ] `--json` конверт меняется только аддитивно (`config.detected_stacks`); существующие поля, их типы и порядок не тронуты.
- [ ] Под `--no-color`, non-tty и `NO_COLOR` шапка печатается обычным текстом без ANSI, спиннер по-прежнему деградирует в одну строку на фазу.
- [ ] Elapsed не появляется для фаз короче порога и не ломает очистку строки (`\r\x1b[2K`) при `stop`.
- [ ] `docker compose run --rm lint`, `test`, `race` — чисто.

## Regression Tests

- Non-tty прогон `scan`: golden-вывод содержит шапку до результатов и не содержит ANSI.
- `--json`: конверт разбирается прежними тестами; новое поле присутствует и не смещает существующие.
- Проект с одним обнаруженным стеком и проект с несколькими: `Detected:` печатается в обоих случаях.
- Drift-сценарий (persisted stack не совпадает с обнаруженным): шапка и варнинг не дублируют друг друга.
- `spinner_test.go`: elapsed не рисуется до порога, рисуется после; `stop` полностью очищает строку с таймером.

## Related

- Продолжение: `docs/backlog/todo/26-07-26-app-scan-progress-context-b-step-counts.md`
- Предыдущий прогресс-индикатор: `docs/done/long/25-07-26-app-scan-progress-indicator.md`
- Порядок разрешения стека: `docs/product/architecture/stack-resolution.md`

[Short summary](../short/26-07-26-app-scan-progress-context-a-preflight-header.md)
