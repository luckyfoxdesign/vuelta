---
type: done_short
status: done
project: app
created: 2026-07-13
area:
  - scope
  - acceptance
related_code:
  - app/README.md
  - app/Makefile
  - app/internal/testfixture/
  - app/internal/pipeline/pipeline_test.go
  - docs/runbook-local.md
---

# vuelta — часть E: цель, границы и критерии приёмки

**Commits:**
- app `e7b6f9f` — "feat: bootstrap vuelta app"

## What Changed

- Closed the shared acceptance task after Parts A–D and F–I were complete.
- Clarified the local runbook’s evidence mapping: criterion #12 covers signed candidate rollback; criterion #14 covers exact-digest Docker CVE findings.
- Verified the Docker test suite, race detector, lint, and Darwin/Linux cross-builds.

[Full plan](../long/13-07-26-app-init-e-acceptance.md)
