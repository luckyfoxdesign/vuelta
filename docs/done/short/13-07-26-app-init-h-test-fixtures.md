---
type: done_short
status: done
project: app
created: 2026-07-13
area:
  - testing
  - fixtures
  - acceptance
related_code:
  - app/internal/testfixture/
  - app/internal/pipeline/pipeline_test.go
  - app/internal/sandbox/sandbox_test.go
  - app/internal/testrunner/testrunner_test.go
  - app/testdata/fixtures/
---

# vuelta — часть H: fixtures и моки для локальной проверки

**Commits:**
- app — no Git commit: `app/` is not a Git repository; at the user's direction its changes remain on disk uncommitted.

## What Changed

- Added deterministic Python, Node, and Docker project fixtures, plus failing-test and fixed-CVE scenarios; each is copied into a fresh temporary Git repository by one setup helper.
- Added hostile postinstall, symlink-escape, and isolated `bad-compose-*` fixtures that exercise fail-closed sandbox and Compose policy behavior before Docker is invoked.
- Added deterministic mock Claude, paginated GitHub alerts, mutable-tag registry, and deploy target stand-ins; the deploy mock is exercised through the configured queue-file candidate transport.
- Updated the pipeline and sandbox tests to consume fixtures, then documented the fixture-to-acceptance mapping in the app README and local runbook.

[Full plan](../long/13-07-26-app-init-h-test-fixtures.md)
