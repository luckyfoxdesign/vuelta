# GitHub-Built Zero-Edit Blue-Green Deployment

**Commits:**
- app `92a1f7d` — "feat: add zero-edit blue-green deployment"

## What Changed

- Added automatic read-only deployment discovery for configured workspaces;
  generated Compose overlays and gateway state stay outside managed projects.
- Added a central GitHub-hosted release engine that verifies the exact source
  SHA's existing CI checks, builds without source or registry credentials, and
  publishes an OCI-labelled immutable image to GHCR.
- Added idempotent `deploy sync`, plan, status, one-project reconciliation and
  immutable rollback commands backed by durable SQLite release state.
- Added resource preflight, exact-image verification, global deployment
  locking, blue/green slots, health checks, route smoke checks, graceful drain
  and rollback to the recorded previous digest.
- Added a minimal machine-owned gateway that works behind existing fixed Nginx
  Docker upstreams or reviewed generated Traefik routing without modifying
  either proxy configuration.
- Added exact expiring migration approvals, typed operation events and
  notification outbox records while keeping Telegram transport outside Vuelta.
- Updated machine configuration, systemd units, README, project map and the
  production runbook. Docker test, race, lint and build checks pass.
- Moved the real GitHub/GHCR and production traffic/rollback exercise to
  `docs/backlog/todo/31-07-26-app-zero-edit-deploy-production-acceptance.md`.

[Full plan](../long/30-07-26-app-github-built-blue-green-deploy.md)
