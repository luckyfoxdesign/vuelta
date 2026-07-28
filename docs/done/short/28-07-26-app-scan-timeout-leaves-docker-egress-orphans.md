---
type: done_short
status: done
project: app
created: 2026-07-28
area:
  - cli
  - scan
  - docker
  - egress
related_code:
  - app/cmd/vuelta/cleanup_guardian.go
  - app/internal/scancontainer/scancontainer.go
  - app/internal/egress/egress.go
  - app/internal/runlease/
---

# Reclaim Scan Docker Resources After Forced Exit

**Commits:**
- app `923f653` — "fix: reclaim scan resources after parent exit"

## What Changed

- Added exact owner, lifecycle-contract, invocation, and resource labels to
  ephemeral scanner and managed-egress Docker resources.
- Added a detached cleanup guardian that detects forced parent termination and
  performs bounded, label-scoped cleanup.
- Added stale-resource recovery under the managed-egress lifecycle lock so a
  subsequent scan does not fall back because of an interrupted predecessor.
- Preserved configured persistent egress resources by omitting invocation
  leases from their lifecycle.
- Added a real forced-parent-termination regression test plus Docker-boundary
  tests; full tests, race tests, lint, and build pass.

---
[Full plan](../long/28-07-26-app-scan-timeout-leaves-docker-egress-orphans.md)
