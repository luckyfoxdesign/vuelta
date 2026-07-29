---
type: done_long
status: done
project: app
created: 2026-07-29
area:
  - security
  - diagnostics
  - containers
related_code:
  - app/cmd/vuelta/scan.go
  - app/internal/vulnscan/database.go
  - app/internal/vulnscan/platform.go
  - app/internal/vulnscan/vulnscan.go
related_docs:
  - docs/backlog/todo/17-07-26-app-phase1-9-linux-engine-scan-smoke.md
source:
  kind: observation
---

**Commits:**
- app `4ab1cac` — "fix: classify scanner platform mismatches"

# Classify scanner platform mismatches before Trivy DB invalidation

**Status:** done
**Last checked:** 2026-07-29

## Goal

Report scanner image/runtime incompatibility as its own actionable failure and
leave a valid Trivy database cache unchanged.

## Context

The Linux/amd64 real-engine acceptance run found that an arm64-specific Trivy
manifest fails with `exec format error`. The database-acquisition classifier
previously fell through to `invalid_database`, even though the database was
not the failing component, and cleanup then removed the candidate DB volume.

The immediate default-image problem was fixed by pinning a multi-platform OCI
index. The classification flaw could still recur for operator-provided scanner
images or future manifest mistakes.

## Implementation Steps

1. Chose a stable non-database scanner failure instead of an extra registry
   preflight.
2. Recognized bounded Docker diagnostics for `exec format error`, missing
   platform manifests, and image/runtime platform conflicts.
3. Returned the platform failure before database reset, retry, invalidation,
   or cleanup.
4. Mapped the failure to the public `scanner_platform_mismatch` code with a
   safe, actionable hint.
5. Added unit tests for both diagnostic families, cache preservation, and the
   public failure contract.

## Definition Of Done

- [x] Scanner platform mismatches are not reported as `trivy_database_invalid`.
- [x] A platform mismatch does not remove a valid Trivy database cache.
- [x] Public diagnostics identify the incompatible scanner image/runtime
      boundary without leaking untrusted output.
- [x] Unit tests cover architecture mismatch and preserve existing database,
      transport, integrity, authorization, policy, and cancellation categories.

## Verification

- `docker compose run --rm test`
- `docker compose run --rm lint` — `0 issues`

## Related

- Deferred Linux Engine verification:
  `docs/backlog/todo/17-07-26-app-phase1-9-linux-engine-scan-smoke.md`

---
[Short summary](../short/29-07-26-app-classify-scanner-platform-mismatch.md)
