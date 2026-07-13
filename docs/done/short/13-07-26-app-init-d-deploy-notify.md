---
type: done_short
status: done
project: app
created: 2026-07-13
area:
  - deploy
  - cli
  - ops
related_code:
  - app/cmd/vuelta/main.go
  - app/deploy/com.vuelta.run.plist
  - app/deploy/vuelta.service
  - app/deploy/vuelta.timer
  - app/internal/config/config.go
  - app/internal/gitops/gitops.go
  - app/internal/logging/logging.go
  - app/internal/notify/notify.go
  - app/internal/pipeline/pipeline.go
  - app/internal/tasks/tasks.go
---

# vuelta — часть D: deploy-кандидаты, уведомления, CLI и логи

**Commits:**
- app — no commit: `app/` has no Git repository; at the user's direction its changes remain on disk as an uncommitted working folder.

## What Changed

- Added immutable deploy candidates with versioned, private append-only queue records and signed annotated Git tags. Candidates require full approved commit SHA plus verified image and manifest digests; they are idempotent by project, commit, and image digest.
- Added `run`, `scan`, `config validate`, `tasks list`, and `deploy enqueue` CLI flows, project filtering, default config path support, and documented exit status semantics.
- Added compact secret-free run summaries for webhook/Telegram and a message-only notifier boundary. Security blocks count as monitored failures.
- Added local structured operational/audit logging with 0700/0600 permissions, size rotation, JSON mode, and defensive redaction of secret-like fields.
- Added launchd and systemd scheduling examples, updated the README/project map, and covered queue/logging/summary behavior with tests.

Verified via Docker `test`, `race`, `lint`, and `build` (all clean).

---
[Full plan](../long/13-07-26-app-init-d-deploy-notify.md)
