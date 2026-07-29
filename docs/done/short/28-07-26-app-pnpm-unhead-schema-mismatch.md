---
type: done_short
status: done
project: app
created: 2026-07-28
area:
  - scanning
  - node
  - reliability
---

# Accept The Supported Pnpm Output Emitted By Unhead

**Commits:**
- app `dcc7188` — "fix: support pnpm catalog corpus scans"

## What Changed

- Identified the apparent schema mismatch as a bracketed pnpm catalog error
  caused by omitting the reviewed `pnpm-workspace.yaml`.
- Allowed the pinned Unhead scenario to opt into validated project manager
  configuration without changing the default fail-closed behavior.
- Classified `[ERR_PNPM_*]` output as a bounded package-manager failure and
  preserved its real exit code.
- Added strict candidate-version checks plus sanitized pnpm 11.15.1 golden
  fixtures and updater/decoder regressions.
- Confirmed both real Unhead passes complete candidate scanning with 23
  candidates; full tests, race tests, and lint pass.

---
[Full plan](../long/28-07-26-app-pnpm-unhead-schema-mismatch.md)
