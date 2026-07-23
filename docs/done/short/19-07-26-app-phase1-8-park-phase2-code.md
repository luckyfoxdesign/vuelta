---
type: done_short
status: done
project: app
created: 2026-07-19
---

# Парковка кода фазы 2 вне сборки Vuelta

**Commits:**
- app `7ff1078` — "feat: park deploy code in attic"
- app `41f0404` — "feat: park autofix code in attic"
- app `cca6024` — "feat: park local execution code in attic"

## What Changed

- Добавлен gitignored `app/attic/` с вложенной Go module boundary, поэтому локально сохранённый код не попадает в `go build ./...`.
- Удалены из tracked build и CLI deploy/tasks, autofix и host-local execution; физические копии сохранены в attic и Git-истории.
- Удалён `--execution`; зарегистрированные и adhoc-проекты теперь используют только контейнерные package-manager и scanner процессы.
- Container-only adhoc detection и private-copy allowlist сохранены в новом `internal/adhoc`.
- `gitops`, `testrunner`, scheduler-примеры и активная валидация digest-pinned toolchain overrides оставлены замороженными.
- Docker build, test, race и lint прошли; CLI regression-тесты отклоняют удалённые команды и флаги.

[Full plan](../long/19-07-26-app-phase1-8-park-phase2-code.md)
