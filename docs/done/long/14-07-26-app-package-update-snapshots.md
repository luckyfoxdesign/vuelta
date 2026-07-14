**Commits:**
- app `9e3db1c` — "feat: add package update snapshots"

---
type: task
status: todo
project: app
created: 2026-07-14
area:
  - cli
  - updater
  - scanner
  - cache
related_code:
  - app/cmd/vuelta/main.go
  - app/internal/pipeline/pipeline.go
  - app/internal/scanner/scanner.go
  - app/internal/updater/updater.go
  - app/internal/updater/updater_stacks.go
  - app/internal/config/config.go
source:
  kind: discussion
---

# Разделить поиск обновлений пакетов и их применение

**Status:** todo, not started
**Last checked:** 2026-07-14

## Goal

Сделать поиск доступных обновлений пакетов отдельной read-only операцией, а
применение — отдельной операцией по сохранённому снимку. Пользователь должен
иметь возможность получить список кандидатов один раз и безопасно использовать
его для обновления, пока снимок не утратил актуальность.

## Context

Сейчас updater сам ищет и сразу применяет новые версии в sandbox в составе
`vuelta run`. Существующая команда `vuelta scan` выполняет CVE/security scan;
её нельзя неявно переопределять как поиск обновлений пакетов. Нужен отдельный
явный интерфейс для package-update scan и сохранённый план, чтобы read-only
проверку можно было запускать по расписанию или перед ручным подтверждением.

Снимок является планом, а не источником истины для записи: к моменту применения
репозиторий, конфигурация, реестр или доступность версии могли измениться.

## Implementation Steps

1. Спроектировать совместимый с текущим CLI интерфейс для создания и выбора
   package-update snapshot (не меняя семантику `vuelta scan`), форматы
   машиночитаемого и человекочитаемого результата, а также код ошибки для
   отсутствующего, просроченного или невалидного снимка.
2. Добавить отдельный read-only пакет/стадию, который для каждого явно
   сконфигурированного workspace определяет доступные обновления для
   поддерживаемых package managers и разрешённых Docker image digests. Он не
   должен менять manifest, lock-файлы, рабочее дерево или создавать commit.
3. Сохранять snapshot атомарно в локальном state-каталоге с opaque ID, временем
   создания и истечения, версиями-кандидатами, идентификатором workspace,
   canonical path/remote, base revision и хешами разрешённых входных файлов.
   Не сохранять секреты, содержимое `.env`, токены или произвольные логи
   инструментов. TTL должен иметь безопасное значение по умолчанию и явную
   конфигурацию/документацию.
4. Изменить update-путь так, чтобы при передаче snapshot ID он применял только
   выбранные из снимка кандидаты и до записи заново проверял актуальность:
   TTL, workspace/config/update policy, чистоту и revision/хеш входных файлов,
   существование кандидата и `min_release_age_days`. При расхождении завершать
   операцию без изменений с понятной причиной и требованием нового scan.
5. Сохранить текущие guarantees: package-manager команды выполняются только в
   hardened контейнере с разрешённым egress; scan-контейнер read-only и не
   выполняет install/update scripts. Полный `vuelta run` сохраняет свой
   существующий security baseline/post-check и не может применять устаревший
   snapshot без той же валидации.
6. Покрыть unit/integration тестами создание и повторное использование
   snapshot, истечение TTL, несовпадение SHA/manifest/config, отсутствие или
   подмену ID, пустой список обновлений и гарантии отсутствия изменений при
   неуспешной валидации. Обновить README, `config.example.yaml` и
   `app/PROJECT_MAP.md`.

## Definition Of Done

- [ ] Поиск кандидатов на обновление запускается отдельно от их применения и
  не меняет пользовательские файлы.
- [ ] Existing `vuelta scan` остаётся командой security/CVE scan; package scan
  имеет отдельную недвусмысленную команду или подкоманду.
- [ ] Результат package scan можно выбрать для update по opaque ID до истечения
  настроенного TTL.
- [ ] Update отвергает просроченный, чужой, повреждённый или неактуальный
  snapshot до запуска package manager и сообщает причину.
- [ ] Snapshot не содержит секретов или неразрешённого содержимого проекта;
  его запись защищена от частичной записи и path traversal.
- [ ] Container/egress isolation и pre/post security gates не ослаблены.
- [ ] Новые сценарии покрыты тестами; `docker compose run --rm test` и
  `docker compose run --rm lint` проходят.

## Related

- `docs/done/long/13-07-26-app-init-b-pipeline.md`
- `docs/done/long/13-07-26-app-init-f-runner-isolation.md`
- `docs/done/long/13-07-26-app-fix-updater-command-isolation.md`

[Short summary](../short/14-07-26-app-package-update-snapshots.md)
