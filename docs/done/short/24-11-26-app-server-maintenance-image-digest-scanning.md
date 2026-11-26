---
type: done_short
status: done
project: app
created: 2026-11-24
campaign: server-maintenance
task_id: SM-08
labels:
  - server-maintenance
---

# SM-08 — Скан готовых образов по immutable digest

**Commits:**
- app `3552b37` — "feat: scan complete published images by immutable digest"

## What Changed

- Добавлена `vuelta scan image`: versioned JSON на stdin, точный allowlist repositories и полный OS/library-скан опубликованного образа по digest/platform через существующую контейнерную границу Trivy.
- JSON содержит project/SHA/digest/platform, время скана, свежесть vulnerability DB, findings, coverage и сравнение с production-экспортом. Другой digest не подтверждает production; `matches_export` означает только совпадение переданных метаданных.
- Неполные metadata/inventory, EOL OS, stale/missing DB и ошибки скана/cleanup не превращаются в clean success. OS-only/scratch образы без обеих inventory консервативно возвращают partial.
- Добавлены временный writable Java cache для non-root scanner и пустой Docker credential path; зависимостей и сервисов не добавлено. [Контракт и CI/SM-06c](../../product/architecture/image-digest-scanning.md).
- Docker test, lint и build прошли; при закрытии повторный lint: 0 issues. Digest fixtures синтетические, live registry acceptance не проводилась. Реальный локальный Docker smoke check подтвердил права cache-каталога рядом с DB volume. Production и secrets не использовались.

[Full plan](../long/24-11-26-app-server-maintenance-image-digest-scanning.md)
