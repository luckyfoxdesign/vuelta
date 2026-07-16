# Production Runbook

<!-- TEMPLATE: fill placeholders for your project and delete this comment.
     This is an operational deploy/incident reference. Commands should be copy-pasteable. -->

Operational reference for deploying `vuelta`.

Production routing/TLS for `vuelta.luckyfox.design` is provided by the external `dev/traefik-apps` project; the app connects to its shared network via Docker Compose/Traefik labels rather than running its own nginx.

All commands run on `[your-server-alias]` as `[user]`. VPS project path: `[~/project-path]`.

## Environment

`.env` lives on the server at `[~/project-path]/.env` and is not committed. Minimum required variables:

```text
# Group by service: database, external APIs, app secrets.
DATABASE_URL=
# SECRET_KEY=<strong-random>
# THIRD_PARTY_API_KEY=
LOG_LEVEL=info
```

<!-- Mark variables required by compose.prod.yml, especially those using `:?`. -->

## SSH

```bash
ssh [your-server-alias]
```

Agent rules on the server: start read-only (`ps`, `logs`, `git log`); do not change firewall, `sshd_config`, TLS certs, user accounts, or `.env` unless the task explicitly asks.

## Server Security Baseline

<!-- Fill in what is actually configured on the VPS so agents and humans can verify it, e.g.:
     - firewall: ufw, only 22/80/443 open
     - ssh: key-only auth, root login disabled
     - fail2ban on sshd
     - TLS: certbot auto-renew (systemd timer)
     - docker: no containers with published ports besides those routed through `dev/traefik-apps` -->

| Control | Status / How to verify |
|---|---|
| Firewall | <!-- `sudo ufw status` --> |
| SSH hardening | <!-- key-only, no root login --> |
| TLS renewal | <!-- `systemctl list-timers | grep certbot` --> |
| Exposed ports | <!-- `docker ps --format '{{.Names}}\t{{.Ports}}'` --> |

## Pre-Deploy Checks

Run locally before every deploy:

```bash
cd app
docker compose run --rm test
docker compose run --rm race
docker compose run --rm lint
docker compose run --rm build
make build-linux
```

For a scheduler release, install the matching `vuelta-linux-amd64` and
`vuelta-scheduler-linux-amd64` artifacts together. Review
`deploy/vuelta.service`, `deploy/vuelta.timer`, and the scheduler's explicit
`--failure-policy` and `--findings-policy` before enabling the timer. The
scheduler must invoke one JSON scan and one confirmed JSON update per ready
snapshot; do not replace it with a shell parser or a hidden batch command.

The Vuelta repository ships static CLI binaries and has no
`compose.prod.yml`. Production projects managed by Vuelta must run their own
Compose validation with `config --quiet` so interpolation is checked without
printing secret values.

<!-- If the prod stack can run locally, add the commands to start it against a local .env
     and hit the healthcheck before deploying. -->

Then:

- Review the outgoing diff for hardcoded secrets, debug leftovers, and weakened security config: `git log -p origin/main..HEAD` or a security review of the branch.
- If the change adds env variables: document them in `.env.example` and add real values to the server `.env` before deploying code that requires them.
- If the change includes migrations: confirm a fresh backup exists (see Backup / Restore).

## Verified Production Deploy

Do not deploy from a server checkout with `git pull`, rebuild an image on the
server, or select an image tag. The production worker accepts a CI-delivered
candidate only when its signed queue record or signed annotated tag and signed
manifest match the candidate ID, project, commit SHA, image digest, and
manifest digest.

1. Install `deploy/vuelta-deploy-worker.service` and
   `deploy/vuelta-deploy-worker.timer` with a dedicated `vuelta-deploy` user.
   Its state, queue, and manifest directories must be `0700`; their files must
   be `0600`. The worker has public Ed25519 verification keys in
   `/etc/vuelta/config.yaml`; private signing keys remain in CI/delivery.
2. Configure one allowlisted image repository, fixed Compose file/service,
   HTTPS (or loopback HTTP) health URL, and smoke URL per project. The service
   image must be `${VUELTA_IMAGE}`.
3. Enable the timer. It runs `vuelta deploy worker /etc/vuelta/config.yaml`,
   pulls only `repository@sha256:<candidate-digest>`, saves the current
   RepoDigest as its rollback target, then performs health and smoke checks.

For a manual, read-only check, inspect the service/timer and the secret-free
worker status records. Do not print the production config or `.env`:

```bash
ssh [your-server-alias] "systemctl status vuelta-deploy-worker.timer --no-pager"
ssh [your-server-alias] "journalctl -u vuelta-deploy-worker.service -n 50 --no-pager"
```

The worker transitions candidate state through `pending`, `running`,
`healthy`, `failed`, or `rolled_back`. On any deploy timeout, failed health or
smoke check, or a restart while `running`, it deploys the saved previous digest
and repeats the health check. Alerts carry only project, candidate ID, status,
and image digest.

## Rollback

Automatic rollback is the normal path. If it reports `failed` because the
previous digest is unavailable or unhealthy, stop further candidate delivery,
preserve `/var/lib/vuelta/deploy-state/` for investigation, and use the
project's separately approved break-glass adapter to deploy the recorded
`previous_digest`. Verify health before accepting another candidate. Never use
`git checkout`, a mutable tag, or a server-side image build as rollback.

Database migrations are not part of this worker. Run them only through a
separately approved migration adapter with a current backup, proven
reversibility, and a documented data rollback plan.

## Backup / Restore

<!-- If a database exists, document backup and restore commands. Example for Postgres:

ssh [your-server-alias]
cd [~/project-path]
set -a; . ./.env; set +a
docker compose -f compose.prod.yml exec -T postgres \
  pg_dump -U "$POSTGRES_USER" -d "$POSTGRES_DB" --format=custom --no-owner \
  > "backups/[project]-$(date -u +%Y%m%dT%H%M%SZ).dump"

Restore:
docker compose -f compose.prod.yml exec -T postgres \
  pg_restore -U "$POSTGRES_USER" -d "$POSTGRES_DB" --clean --if-exists --no-owner \
  < backups/[project]-<timestamp>.dump

Move backups off the VPS with scp/rsync or offsite storage. -->

## Health And Observability

| Service | Strategy |
|---|---|
| `[service]` | <!-- Docker healthcheck / restart policy / Sentry / logs --> |

## Useful Commands

```bash
docker compose -f compose.prod.yml ps
docker compose -f compose.prod.yml logs --tail 200 [service]
```
