---
type: done_short
status: done
project: app
created: 2026-07-28
area:
  - cli
  - scan
  - vulnerability
related_code:
  - app/internal/scancontainer/scancontainer.go
  - app/internal/vulnscan/database.go
  - app/internal/vulnscan/vulnscan.go
---

# Fix Trivy Database Cache Ownership And Reuse

**Commits:**
- app `f9bb5d5` — "fix: stabilize Trivy cache lifecycle"

## What Changed

- Replaced `docker cp` into a never-started loader with hardened started
  containers that set the managed database volume to `65532:65532` and
  `0700`.
- Kept the managed Trivy database mount writable for SQLite compatibility
  state while preserving the read-only scanner root filesystem and non-root
  scanner user.
- Retained the digest-pinned Trivy image under a deterministic local cache tag
  so approved dangling-image cleanup does not force another image download.
- Added direct lifecycle regression coverage; full tests and lint pass, and a
  fresh two-pass corpus case completes the vulnerability stage both times.
- Split the externally timed-out scan cleanup problem and the broader
  last-known-good/TTL refresh policy into dedicated backlog items.

---
[Full plan](../long/28-07-26-app-trivy-db-volume-ownership-not-applied.md)
