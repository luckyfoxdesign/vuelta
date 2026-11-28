---
type: done_short
status: done
project: app
created: 2026-11-28
---

# Report native Trivy database cache reuse and acquisition

**Commits:**
- app `54132fa` — "feat: expose native Trivy database cache observations"
- app `eeb74d3` — "test: retain bounded database cache acceptance evidence"
- app `36ef129` — "test: preserve bounded cache evidence when acceptance fails"

## What Changed

- Added optional database_caches observations to package and built-image scan JSON:
  native scanner/cache identity, status, validated timestamp and download attempts.
  Existing DB selection, freshness, integrity, retries and failure behavior remain.
- Added native/CLI regressions and a bounded CI JSON artifact retained on success
  or failure, with explicit field projection excluding paths and diagnostics.
- Completed lint, test, race and build gates. Linux CI
  [46178014473](https://github.com/luckyfoxdesign/vuelta-cli/actions/runs/46178014473)
  proved cold miss/1 then hit/0 with the same DB key/timestamp; one review returned
  NO_BLOCKING_FINDINGS. Linux/amd64 binary checksum was verified for handoff.
- Local app/main is 36ef129. Worker adoption remains a separate follow-up;
  no release, worker pin, routine or production settings changed.

---
[Full plan](../long/28-11-26-app-scanner-database-cache-evidence.md)
