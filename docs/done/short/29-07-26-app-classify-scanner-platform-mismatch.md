---
type: done_short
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
---

# Classify Scanner Platform Mismatches Safely

**Commits:**
- app `4ab1cac` — "fix: classify scanner platform mismatches"

## What Changed

- Added the stable public `scanner_platform_mismatch` failure for incompatible
  scanner images and Docker runtime platforms.
- Recognized bounded `exec format error` and missing-platform manifest
  diagnostics without exposing registry output or command arguments.
- Stopped platform failures before Trivy database reset, invalidation, retry,
  or cleanup, preserving an existing valid cache.
- Added regression coverage for both mismatch forms, cache preservation, and
  the safe public error contract.
- Verified the full Docker test suite and lint (`0 issues`).

---
[Full plan](../long/29-07-26-app-classify-scanner-platform-mismatch.md)
