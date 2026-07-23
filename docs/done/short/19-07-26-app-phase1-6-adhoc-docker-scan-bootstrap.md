---
type: done_short
status: done
project: app
created: 2026-07-19
---

# Bootstrap trusted Docker and managed egress for adhoc scans

**Commits:**
- app `5dea1a6` — "feat: bootstrap trusted Docker egress scans"

## What Changed

- Added reviewed `vuelta environment bootstrap` onboarding for explicit local Docker sockets, including daemon identity display, platform normalization, and protected atomic config updates.
- Added an embedded, Vuelta-owned egress-proxy lifecycle with ownership validation, health checks, locking, safe reuse, and invocation cleanup.
- Wired scans to the managed egress runtime so installed binaries no longer require a source checkout or manual Compose proxy startup.
- Added CLI, configuration, regression, and real-engine acceptance coverage; updated the local runbook for the new workflow.

[Full plan](../long/19-07-26-app-phase1-6-adhoc-docker-scan-bootstrap.md)
