**Commits:**
- app `932545f` — "fix: support docker-only candidate scans"

---
type: bug
status: todo
project: app
created: 2026-07-26
area:
  - cli
  - scan
  - ecosystems
related_code:
  - app/internal/updater/snapshot.go
  - app/internal/toolchain/toolchain.go
  - app/internal/scaninput/contract.go
  - app/internal/updater/updater.go
  - app/cmd/vuelta/scan.go
related_docs:
  - docs/product/architecture/ecosystem-adapters.md
  - docs/product/architecture/stack-resolution.md
  - docs/done/long/26-07-26-app-image-scan-digest-resolution.md
source:
  kind: observation
---

# Docker-Only Project Fails Its Candidate Stage With "unsupported ecosystem: docker/"

**Status:** todo, not started
**Last checked:** 2026-07-26

## Goal

Проект без пакетного менеджера — только `Dockerfile` — должен успешно проходить стадию `candidate` и сканировать свои runtime-образы. Сейчас такой скан всегда partial, и образы не проверяются вообще.

Это не редкий крайний случай: у всех docker-only проектов пользователя (`landing`-типа сервисы, где зависимости ставятся внутри образа) единственный источник обновлений — базовый образ, и именно он сейчас недоступен.

## Context

Наблюдение из реального прогона `vuelta scan -d <docker-only-project>`:

```text
Result: partial scan.

Error: unsupported ecosystem: docker/
Hint: Review the package-manager and container diagnostics
  stage: candidate
```

Конфиг при этом онбординжен корректно: `stack: docker`, `package_manager: ""`, `docker_images.runtime_images: [node:20-alpine]`.

### Причина

`ResolveCandidateScannerWithOptions` (`app/internal/updater/snapshot.go:79`) первой же строкой безусловно вызывает `toolchain.ValidateManagerSupport(ws.Stack, ws.PackageManager)` (`snapshot.go:80`). Та функция (`app/internal/toolchain/toolchain.go:64`) делает `registry.Lookup(stack, manager)` по каталогу встроенных адаптеров.

В каталоге зарегистрированы только `node/npm`, `node/pnpm`, `node/bun`, `python/{poetry,uv,pip-tools,requirements}` (`app/internal/ecosystems/catalog/catalog.go:15`). Адаптера `docker` там нет и по дизайну быть не должно — docker не является ecosystem-адаптером, это отдельный источник кандидатов. Lookup возвращает `*ecosystem.UnsupportedError` с ключом `Key{Stack: "docker", PackageManager: ""}`, чей `String()` склеивается как `stack + "/" + pm` (`app/internal/ecosystem/ecosystem.go:54`) — отсюда и хвост `docker/` в тексте.

Ошибка всплывает в `scanPackages` и записывается как отказ стадии в `app/cmd/vuelta/scan.go:799`, следом `release_age` помечается unavailable, `snapshot` — not_requested.

Ключевое: `dockerCandidateScanner` подключается ниже, на `snapshot.go:139`, под условием `ws.DockerImages != nil`. До него управление не доходит — выход происходит на строке 80. То есть падает не сканирование образов, а проверка, которая к docker-пути вообще не относится.

### Почему это регрессия

Коммит `a8a1ceb` («feat: extract ecosystem adapters and add deterministic stack resolution») заменил тело `ValidateManagerSupport`. Было:

```go
func ValidateManagerSupport(stack, manager string) error {
	if stack == config.StackNode && manager == "bun" {
		return errors.New("node/bun package scanning is unsupported: ...")
	}
	return nil
}
```

Стало — безусловный `registry.Lookup`. Для docker-only workspace старая версия молча возвращала `nil`, новая возвращает ошибку. Guard при рефакторинге не перенесли.

### Почему это именно пропущенный guard, а не новый инвариант

Соседние места docker-путь учитывают явно:

- `app/internal/scaninput/contract.go:53` — `PackageContract` возвращает пустой контракт для `stack == docker && pm == ""`;
- `app/internal/updater/updater.go:271` — `ResolveWithDocker` отдельной веткой пропускает docker без package-manager updater;
- `app/internal/updater/snapshot.go:89` — ошибка `candidateScannerProvider` намеренно игнорируется при `ws.PackageManager == ""`, то есть функция уже рассчитана на workspace без менеджера;
- `app/internal/updater/snapshot.go:151` — `ResolveToolchainProfile` рано возвращает `nil` при пустом `PackageManager`;
- `app/cmd/vuelta/scan.go:766` — подготовка toolchain выполняется только при `PackageManager != ""`.

Все остальные вызовы `ValidateManagerSupport` уже защищены на стороне вызывающего: `app/internal/configinit/init.go:401` (`if stack != config.StackDocker`), и через `toolchain.Select` — `app/cmd/vuelta/project.go:132, 219, 300, 311`, каждый под `PackageManager != ""`. Незащищённый вызов ровно один — `snapshot.go:80`.

## Implementation Steps

1. В `ResolveCandidateScannerWithOptions` (`app/internal/updater/snapshot.go:80`) вызывать `ValidateManagerSupport` только при `ws.PackageManager != ""`. Это соответствует конвенции всех прочих вызовов — guard на стороне вызывающего, а не внутри валидатора.

   Альтернатива — ранний `return nil` внутри самой `ValidateManagerSupport` для `stack == config.StackDocker && manager == ""`. Она хуже: функция начнёт молча принимать бессмысленные пары вроде `node/""`, а её контракт («проверить менеджер») размывается. Выбрать вариант с call-site guard, если при реализации не обнаружится третьего вызывающего, которому нужна защита внутри.

2. Проверить остаток пути для docker-only workspace после снятия блокировки: `packageContract` пустой (`contract.go:53`), `scanners` остаётся пустым, `dockerCandidateScanner` добавляется на `snapshot.go:139`, `combinedScanner` отдаёт кандидатов по образам. Убедиться, что `combinedScanner` корректно работает с ровно одним сканером и не требует непустого package-контракта.

3. Убедиться, что имя инструмента в отчёте — `docker-registry` (`app/cmd/vuelta/scan.go:1274`), а не `package-manager`, и что стадия `candidate` получает `succeeded`.

## Expected Behaviour After Fix

Скан docker-only проекта завершается стадией `candidate: succeeded`, инструмент `docker-registry: used`, кандидаты — обновления digest'ов из `docker_images.runtime_images`.

Отдельно и намеренно: при `min_release_age_days > 0` (дефолт `7`, `app/internal/config/config.go:366`) docker-кандидаты получают `ReleaseAgeVerified = false` из-за `candidates[index].Kind != "docker"` в `app/cmd/vuelta/scan.go:806`, и стадия `release_age` становится `unverified` с предупреждением. Это существующее проектное решение — у digest'ов образов нет метаданных о возрасте релиза. **Не считать это вторым багом** и не «чинить» в рамках этой задачи; если формулировка предупреждения для docker-only проекта окажется вводящей в заблуждение, завести отдельную задачу на текст.

## Definition Of Done

- [x] `vuelta scan -d <docker-only-project>` возвращает полный скан, а не partial; `unsupported ecosystem: docker/` не появляется ни в ошибках, ни в предупреждениях.
- [x] Кандидаты по runtime-образам из `docker_images` попадают в отчёт.
- [x] Поведение проектов с непустым `package_manager` не изменилось: `node/bun` по-прежнему отклоняется своим `UnsupportedReason`, неизвестная пара стек/менеджер по-прежнему даёт `ErrUnsupported`.
- [x] `docker compose run --rm lint`, `test`, `race` — чисто.

## Regression Tests

- `internal/updater`: `ResolveCandidateScannerWithOptions` для workspace `{Stack: "docker", PackageManager: "", DockerImages: {...}}` возвращает сканер без ошибки и включает `dockerCandidateScanner`.
- `internal/updater`: тот же workspace с `DockerImages == nil` — поведение осознанно зафиксировать тестом (пустой набор сканеров, не паника).
- `internal/updater`: workspace с неизвестной парой (`{Stack: "elixir", PackageManager: "mix"}`) по-прежнему возвращает `ErrUnsupported` — guard не должен глушить настоящие ошибки.
- `internal/updater`: `node/bun` по-прежнему отклоняется с `CapabilityError`.
- `cmd/vuelta`: сквозной скан docker-only проекта — стадия `candidate` = `succeeded`, инструмент `docker-registry` со статусом `used`.
- `acceptance/realengine_test.go:319` — добавить docker-only кейс в таблицу, если её форма это позволяет.

## Related

- Адаптеры экосистем: `docs/product/architecture/ecosystem-adapters.md`
- Разрешение стека: `docs/product/architecture/stack-resolution.md`
- Резолв digest'ов образов: `docs/done/long/26-07-26-app-image-scan-digest-resolution.md`
- Регрессия внесена коммитом app `a8a1ceb`

[Short summary](../short/26-07-26-app-docker-only-scan-candidate-stage-fails.md)
