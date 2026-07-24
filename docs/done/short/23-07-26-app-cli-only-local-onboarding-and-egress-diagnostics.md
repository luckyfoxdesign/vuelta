---
type: done_short
status: done
project: app
created: 2026-07-23
---

# Простой локальный onboarding и безопасный egress для Vuelta CLI

**Commits:**
- app `f94e608` — "fix: simplify local CLI onboarding"

## What Changed

- README теперь проводит пользователя от `make build-mac` и точного пути бинаря до первого локального скана без ручного редактирования YAML.
- Успешные onboarding-команды печатают следующую команду, сохраняя выбранные бинарь и config path.
- Обычный вывод scan стал компактной таблицей с итогом; технические стадии, входы и предупреждения доступны через `--verbose`, JSON-контракт сохранён.
- При занятых egress-именах CLI автоматически выбирает изолированные управляемые имена, не останавливает и не удаляет чужие или Compose-owned ресурсы.
- Временные Vuelta-owned egress-контейнер и сеть удаляются после scan; старый development egress убран из `compose.yml`.
- Тесты, race, lint, real-engine сборка и CLI-only smoke для npm и requirements на macOS прошли.

[Full plan](../long/23-07-26-app-cli-only-local-onboarding-and-egress-diagnostics.md)
