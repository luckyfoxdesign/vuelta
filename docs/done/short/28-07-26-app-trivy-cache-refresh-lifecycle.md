---
type: done_short
status: done
project: app
created: 2026-07-28
area:
  - scan
  - vulnerability
  - docker
related_code:
  - app/cmd/vuelta/scan.go
  - app/internal/scancontainer/scancontainer.go
  - app/internal/vulnscan/database.go
  - app/internal/vulnscan/vulnscan.go
---

# Make Trivy Cache Refresh Safe And Predictable

**Commits:**
- app `b5abd57` — "fix: harden Trivy cache refresh lifecycle"

## What Changed

- Added two managed database generations per pinned Trivy digest so a refresh
  is downloaded and validated without replacing the last known-good cache.
- Kept refreshes behind one cross-process lock; fresh caches are reused without
  another download and concurrent stale scans perform one refresh.
- Added schema, timestamp, freshness, and offline integrity checks before a
  candidate database becomes active.
- Preserved stale fallback data after failed refreshes while failing closed and
  reporting explicit `cache_status` and `database_age_hours` values.
- Kept digest-pinned scanner images under deterministic local tags so approved
  dangling-image cleanup does not remove them.
- Added regression coverage for cache hits, TTL expiry, concurrency, refresh
  failure, invalid candidates, and digest changes; test, race, and lint pass in
  Docker.

---
[Full plan](../long/28-07-26-app-trivy-cache-refresh-lifecycle.md)
