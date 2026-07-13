---
type: done_short
status: done
project: app
created: 2026-07-13
area:
  - security
related_code:
  - app/cmd/vuelta/main.go
  - app/config.example.yaml
  - app/internal/autofix/autofix.go
  - app/internal/config/config.go
  - app/internal/githubalerts/githubalerts.go
  - app/internal/gitops/gitops.go
  - app/internal/pipeline/pipeline.go
  - app/internal/pipeline/security.go
  - app/internal/vulnscan/vulnscan.go
---

# vuelta — часть C: автофикс, CVE-скан и безопасность

**Commits:**
- app — no commit yet: `app/` has no Git repository at the user's request. All code files below remain on disk, uncommitted.

## What Changed

- Replaced the fail-closed security stubs with a baseline/post-check gate: local scanner results are normalized, compared by severity, and block new or worsened findings at the configured threshold.
- Added structured Trivy/OSV scanner handling with fresh-database checks, tracked and expiring vulnerability exceptions, and exact-digest scanning of declared Docker references and runtime images across target platforms.
- Added read-only GitHub Dependabot pagination and Global Security Advisory enrichment; an unavailable required GitHub security source blocks the project.
- Added a one-shot `claude -p` autofix runner in a non-root, capability-dropped, read-only, network-disabled Docker container. The agent gets only `Read,Edit,Grep`; untrusted test output and the allowlisted diff are sent on stdin, not argv or notifications.
- Made the landing-copy sync reject sandbox deletions, so an AI/updater deletion cannot disappear before diff policy enforcement.
- Added unit coverage for secure autofix defaults/container arguments, scanner freshness, GitHub read-only calls, and sandbox deletion rejection.

Verified via `docker compose run --rm test` and `docker compose run --rm lint` (both clean).

---
[Full plan](../long/13-07-26-app-init-c-safety.md)
