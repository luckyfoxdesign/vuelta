**Commits:**
- app `059965e` — "fix: bound sandbox archive extraction and fix partial-sandbox cleanup"

---
type: task
status: done
project: app
created: 2026-07-16
area:
  - security
related_code:
  - app/internal/sandbox/sandbox.go
related_docs:
  - docs/wip/SECURITY_AUDIT_FABLE5.md
source:
  kind: observation
---

# Bound Sandbox Archive Extraction

**Status:** done
**Last checked:** 2026-07-16
**Finding:** F5-MED-009

## Goal

Ограничить disk/inode consumption при создании sandbox из недоверенного Git archive.

## Context

Extractor безопасно проверяет entry type/path, но не ограничивает размер файла, общий размер, количество entries, path depth или path length.

## Implementation Steps

1. Определить conservative hard limits для per-file/total bytes, entry count, depth и path length.
2. Проверять tar header size до записи и фактический copied byte count.
3. Fail closed на malformed/negative/inconsistent metadata.
4. Гарантированно удалять partial sandbox и закрывать active file/process при ошибке.
5. Сделать limits конфигурацией internal policy, не repository input.

## Definition Of Done

- [x] Все archive resource dimensions имеют hard limit.
- [x] Превышение не оставляет partial files/temp directories.
- [x] Existing traversal/symlink/special-file protections сохранены.
- [x] Error безопасен и не содержит unbounded path/data.
- [x] Нормальные supported repositories укладываются в documented defaults.

## Regression Tests

- Synthetic in-memory tar превышает каждый limit отдельно.
- Declared/actual size mismatch и deep path fail closed.
- Малый archive извлекается только в `t.TempDir` и cleanup работает.

## Traceability

`16-07-26-app-bound-sandbox-extraction` → F5-MED-009 → `sandbox.extract` → archive limit/cleanup tests.

[Short summary](../short/16-07-26-app-bound-sandbox-extraction.md)
