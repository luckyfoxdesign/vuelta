**Commits:**
- app `81d0560` — "fix: prompt for missing value on ambiguous scan onboarding"

---
type: task
status: todo
project: app
created: 2026-07-24
area:
  - onboarding
  - ux
related_code:
  - app/cmd/vuelta/scan_config.go
  - app/cmd/vuelta/project.go
  - app/cmd/vuelta/main.go
  - app/internal/configinit/init.go
source:
  kind: observation
---

# Scan: Interactive Stack Selection On Ambiguous Root

**Status:** todo, not started

## Goal

Когда project-local onboarding (`vuelta scan` без `--project`/`--all`) находит несколько поддерживаемых стеков в одном корне (например `Dockerfile`+`compose.yml` и `requirements.txt` одновременно), CLI в интерактивном режиме должен предложить пользователю выбрать стек (и любое другое неоднозначное значение — package-manager, verification, branch, remote), а не сразу падать с ошибкой и завершать команду без записи конфига.

## Context

Обнаружено при попытке project-local скана внешнего проекта с одновременными Docker- и Python-маркерами. `vuelta scan --directory <path>` и `cd <path> && vuelta scan` оба завершаются:

```
vuelta: project detection is ambiguous: --stack is required; detected: docker, python
```

`discovery.BuildWorkspace(input)` (`app/internal/configinit/init.go:380`) вызывает `choose()`/`chooseOptional()` (строки 540-562) для стека, package-manager, verification, branch, remote. Каждая из них при отсутствии явного значения и >1 обнаруженной опции возвращает `*MissingValueError{Flag, Options}` (строки 58-70) — это общий, не специфичный для стека механизм.

`vuelta project add` **уже решает эту проблему** для machine-config пути: `app/cmd/vuelta/project.go:204-220` держит `BuildWorkspace` в цикле, ловит `*configinit.MissingValueError` через `errors.As`, вызывает уже существующий `promptChoice(missing.Flag, missing.Options)` (`main.go:177`) и `setProjectInput(&input, missing.Flag, value)` (`project.go:273`), затем повторяет попытку — так закрываются все виды неоднозначности за один проход, не только стек.

Ровно этого цикла не хватает в project-local пути. В `scan_config.go` (после `configinit.Detect(root)`, строка ~72) вызов на строке 79 — одноразовый:
```go
workspace, err := discovery.BuildWorkspace(configinit.Input{ScanOnly: true})
if err != nil {
    return nil, scanConfigSelection{}, fmt.Errorf("project detection is ambiguous: %w", err)
}
```
Никакого `errors.As(err, &missing)` и prompt-фолбэка нет — независимо от того, TTY это или нет. При этом нужная переменная интерактивности уже вычислена в той же функции на строке 25:
```go
allowMigrationPrompt := !options.jsonOutput && !options.nonInteractive && configinit.IsTerminal(os.Stdin)
```
— её достаточно переиспользовать как guard для prompt-цикла (переименовать/выделить как `interactive`, т.к. используется не только для миграции).

Единственный текущий обходной путь — `vuelta project add <path> --stack <name>`, который по умолчанию пишет в **machine config**, а не в project-local `.vuelta.yaml`, что расходится с задокументированным в `docs/runbook-local.md` project-local flow ("first invocation atomically creates `.vuelta.yaml`").

Runbook сознательно требует fail-closed на неоднозначных корнях ("ambiguous roots fail before any write") — это должно остаться так для `--no-input`/CI. Но для интерактивного терминала (без `--no-input`) отсутствие prompt — чистый UX-пробел: пользователь должен сам знать про `project add --stack` и про то, что нужно указывать конфиг-путь, чтобы не засорить machine config сторонним проектом.

## Implementation Steps

1. В `scan_config.go`, в месте вызова `discovery.BuildWorkspace(configinit.Input{ScanOnly: true})` (строка ~79), завести локальную переменную `input := configinit.Input{ScanOnly: true}` и обернуть вызов в тот же `for`-цикл, что в `project.go:206-220`: `errors.As(err, &missing)` → если `!allowMigrationPrompt` (или отдельно переименованной `interactive`) — возврат текущей ошибки как есть; иначе `promptChoice(missing.Flag, missing.Options)` + `setProjectInput(&input, missing.Flag, value)` и повтор.
2. `promptChoice` и `setProjectInput` уже определены в пакете `main` (`main.go:177`, `project.go:273`) — переиспользовать напрямую, ничего не дублировать. Если `setProjectInput` привязан к специфике `project add` (например, полям, которых нет в scan-контексте), обобщить сигнатуру, а не форкать копию функции.
3. После успешного `BuildWorkspace` путь не меняется: `workspace.Path = "."`, `PlanProjectConfigWrite` → `ApplyProjectOnboarding` пишут `.vuelta.yaml` в корень проекта, как и для однозначного случая.
4. Не менять поведение для `--no-input`/`--json`/non-TTY: fail-closed с текущим текстом ошибки должен остаться (проверить, что все переходы `allowMigrationPrompt=false` действительно покрыты, включая `--json` без TTY).
5. Обновить `docs/runbook-local.md`, где написано "ambiguous roots fail before any write" — уточнить: fail-closed остаётся default для non-interactive/`--json`; интерактивный TTY теперь предлагает выбор перед первой записью.

## Definition Of Done

- [x] Интерактивный `vuelta scan` на ambiguous root предлагает выбор через `promptChoice` (стек и, если возникает следом, package-manager/verification/branch/remote) и создаёт project-local `.vuelta.yaml` с выбранными значениями.
- [x] `vuelta scan --no-input` и `vuelta scan --json` (non-TTY) на ambiguous root не меняют поведение: fail-closed, ничего не пишут.
- [x] Unit-тест на `scan_config.go` покрывает: интерактивный выбор через мок stdin, `--no-input` без выбора, `--json` без выбора, невалидный ввод пользователя в `promptChoice`.
- [x] `docs/runbook-local.md` синхронизирован с новым поведением.

## Related

- `docs/runbook-local.md` — project-local onboarding flow, ambiguous-root fail-closed policy.
- Референсная реализация паттерна: `app/cmd/vuelta/project.go:204-220`.

[Short summary](../short/24-07-26-app-scan-ambiguous-root-interactive-stack.md)
