---
type: done_long
status: done
project: app
created: 2026-07-28
area:
  - scan
  - vulnerability
  - docker
related_code:
  - app/cmd/vuelta/project.go
  - app/cmd/vuelta/scan.go
  - app/internal/scancontainer/scancontainer.go
  - app/internal/vulnscan/database.go
  - app/internal/vulnscan/vulnscan.go
  - app/internal/config/config.go
related_docs:
  - docs/done/short/28-07-26-app-trivy-db-volume-ownership-not-applied.md
source:
  kind: discussion
---

**Commits:**
- app `b5abd57` — "fix: harden Trivy cache refresh lifecycle"

# Make Trivy Image And Database Caching Fresh, Durable, And Predictable

## Goal

Avoid downloading Trivy or its vulnerability database on every scan while
preserving an explicit, testable freshness guarantee.

## Required Policy

- The Trivy scanner image is pinned by digest, retained locally, and reused
  until the configured digest changes.
- Vulnerability database reuse is bounded by
  `vuln_scan.database_max_age_hours`; a fresh database requires no network.
- Concurrent scans share one refresh lock so only one download occurs for a
  stale or missing database.
- A refresh is downloaded and validated before it replaces the last known-good
  database. A failed refresh must not destroy the usable cache first.
- Database schema, timestamps, and integrity are checked before a refreshed
  cache becomes active.
- When refresh fails, Vuelta reports an explicit bounded stale/cache status and
  database age. It must not silently present stale data as fresh.
- Docker cleanup must not remove the retained pinned Trivy image merely because
  it has no ordinary upstream tag.

## Implementation Notes

Scanner-image freshness and vulnerability-data freshness remain separate:

- image upgrades are controlled configuration changes to an exact digest;
- database refreshes are time-based and may occur without changing the image.

Each pinned scanner/database family now owns two deterministic managed volumes.
The refresh lock is shared by both generations. Vuelta keeps the newest valid
generation as the fallback, resets only the inactive generation, downloads the
candidate there, validates its schema and timestamps, and runs an offline Trivy
filesystem probe before selecting it for scans.

A failed refresh removes only the candidate generation. The previous
last-known-good database remains intact, but a database older than
`database_max_age_hours` still fails closed instead of producing a clean scan.
The structured error and capability report expose `cache_status` and
`database_age_hours`.

The scanner image remains pinned to an exact digest and receives a deterministic
`vuelta-scanner-cache:trivy-<digest>` tag. It is therefore reusable locally and
is not considered dangling by the approved Docker cleanup.

The existing digest checks, managed-volume ownership labels, non-root scanner
user, bounded output, egress allowlist, and cross-process file lock remain in
place.

## Definition Of Done

- [x] Two consecutive scans with the same pinned image and fresh database
      perform no second image or database download.
- [x] Changing the pinned image digest fetches and retains exactly the new
      image.
- [x] Expiring the configured database TTL causes one locked refresh.
- [x] A failed refresh preserves the last known-good database and reports its
      stale age according to an explicit policy.
- [x] A validated refresh becomes active without exposing a partially written
      cache to concurrent scanners.
- [x] The approved dangling-image cleanup does not remove retained Trivy
      scanner images.
- [x] Docker-based regression coverage exercises cache hits, TTL expiry,
      concurrent refresh, failed refresh, and digest changes.

## Verification

- `docker compose run --rm test`
- `docker compose run --rm race`
- `docker compose run --rm lint` — 0 issues

---
[Short summary](../short/28-07-26-app-trivy-cache-refresh-lifecycle.md)
