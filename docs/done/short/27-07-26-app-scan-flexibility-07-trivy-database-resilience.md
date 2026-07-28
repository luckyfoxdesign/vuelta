# Resilient Trivy Database Acquisition

**Commits:**
- app `041038d` — "feat: make Trivy database acquisition resilient"

## What Changed

- Added stable Trivy database failure categories with bounded, cancellation-aware retries only for transient transport errors.
- Added a Vuelta-owned, verified Docker volume cache with freshness checks, safe invalidation, and cross-process acquisition coordination.
- Mounted verified databases read-only during scans and kept registry traffic behind the existing managed egress allowlist.
- Preserved package candidates as structured partial results with precise capability, remediation, and bounded retry-history fields when vulnerability scanning remains unavailable.
- Added transport, cache, concurrency, CLI-stage, and offline nested-requirements corpus regression coverage.

[Full plan](../long/27-07-26-app-scan-flexibility-07-trivy-database-resilience.md)
