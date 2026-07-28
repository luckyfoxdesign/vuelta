---
type: task
status: todo
project: app
created: 2026-07-28
area:
  - scan
  - vulnerability
  - docker
related_code:
  - app/internal/scancontainer/scancontainer.go
  - app/internal/vulnscan/database.go
  - app/internal/vulnscan/vulnscan.go
  - app/internal/config/config.go
related_docs:
  - docs/wip/28-07-26-app-trivy-db-volume-ownership-not-applied.md
source:
  kind: discussion
---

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

Keep scanner-image freshness and vulnerability-data freshness separate:

- image upgrades are controlled configuration changes to an exact digest;
- database refreshes are time-based and may occur without changing the image.

Prefer a staged or generation-based database replacement so the current
verified volume remains available until the replacement passes validation.
Do not weaken the existing digest checks, managed-volume ownership contract,
non-root scanner user, bounded output, egress allowlist, or per-volume lock.

## Definition Of Done

- [ ] Two consecutive scans with the same pinned image and fresh database
      perform no second image or database download.
- [ ] Changing the pinned image digest fetches and retains exactly the new
      image.
- [ ] Expiring the configured database TTL causes one locked refresh.
- [ ] A failed refresh preserves the last known-good database and reports its
      stale age according to an explicit policy.
- [ ] A validated refresh becomes active without exposing a partially written
      cache to concurrent scanners.
- [ ] The approved dangling-image cleanup does not remove retained Trivy
      scanner images.
- [ ] Docker-based regression coverage exercises cache hits, TTL expiry,
      concurrent refresh, failed refresh, and digest changes.
