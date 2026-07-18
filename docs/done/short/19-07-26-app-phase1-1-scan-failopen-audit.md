---
type: done_short
status: done
project: app
created: 2026-07-19
---

# Fail-open аудит scan-пути

**Commits:**
- app `a487116` — "fix: make scan failures fail open"

## What Changed

- Инвентаризированы и классифицированы все различимые hard-fail условия scan-пути; update-only предусловия перенесены к snapshot-stage, а container/input hardening сохранён fail-closed внутри соответствующей stage.
- Ошибки изолированы по workspace и stages `vulnerability`, `alerts`, `candidate`: полезные результаты сохраняются как `partial`, warnings попадают в human summary и JSON.
- Введён exit-code контракт: `0` clean, `1` total failure, `5` explicit vulnerability policy, `6` partial; scheduler распознаёт код `6`.
- Regression tests покрывают unsupported workspace, недоступные Docker/GitHub alerts и независимость packages/vulnerability stages; полный test suite и lint зелёные.
- `donutsvg`, `sudokuapp` и `luckyfox.design` возвращают partial vulnerability results с actionable packages warning вместо generic scan failure.

[Full plan](../long/19-07-26-app-phase1-1-scan-failopen-audit.md)
