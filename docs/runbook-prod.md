# Production Runbook

<!-- TEMPLATE: fill placeholders for your project and delete this comment.
     This is an operational deploy/incident reference. Commands should be copy-pasteable. -->

Operational reference for deploying `vuelta`.

Production routing/TLS remains owned by each existing environment. Some
projects use the external `dev/traefik-apps` project; others use Nginx with a
fixed Docker DNS upstream. Vuelta deploy does not edit either proxy or a
managed project.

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

Install the matching `vuelta-linux-amd64` binary. The legacy
`vuelta-scheduler-linux-amd64` is needed only when its compatibility surface
is intentionally used. Install `vuelta-telegram-bridge-linux-amd64` only when
the optional Telegram control surface is enabled. Review `deploy/vuelta.service`,
`deploy/vuelta.timer`, `deploy/vuelta-deploy-worker.{service,timer}`, and
`deploy/vuelta-telegram-bridge.service` before enabling units.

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

## Zero-Edit Production Deploy

Do not deploy from a server checkout with `git pull`, build an application
image on the server, or modify an application's workflow, Dockerfile, Compose,
`.env`, Nginx, or Traefik configuration for Vuelta. The only project inventory
is the existing machine-owned `workspaces[]` list.

Provision the central release boundary once:

1. Publish Vuelta's `.github/workflows/vuelta-release-engine.yml` in the
   allowlisted central repository. Give that workflow a read-only
   `VUELTA_SOURCE_READ_TOKEN` for the exact source repositories whose check
   suites it may verify and whose commits it may check out. Existing project CI
   must report at least one successful check on the exact SHA. The source token
   is absent while project build code runs; the workflow's built-in
   `GITHUB_TOKEN` publishes only to the central GHCR package.
2. Build and publish `deploy/gateway.Dockerfile`, then record its immutable
   `repository@sha256:<digest>` in `deploy.gateway_image`.
3. In the protected machine config, enable deploy and set all four
   `github_actions` release fields: repository, workflow, ref, and registry
   user. Set only the credential variable name in
   `github_actions.token_env`; put the actual credential in the systemd
   service environment, never YAML.
4. Confirm `docker.developer` attests the exact production Docker socket and
   daemon identity. The deploy path uses that reviewed boundary and ignores
   ambient Docker context, credential-helper, proxy, and TLS settings.

No onboarding command is required. Before enabling unattended sync, discover
each exact configured root read-only:

```bash
vuelta --config /etc/vuelta/config.yaml deploy plan PROJECT
vuelta --config /etc/vuelta/config.yaml deploy status PROJECT
```

`deploy plan` reads only root Git/Compose metadata and reports
`Repository writes: none`. Fix ambiguities in the project's normal design;
do not introduce Vuelta-specific configuration there. Typical safe blockers
are multiple conflicting build contexts, missing HTTP health identity, more
than one candidate proxy network, an external companion without a health
check, or unavailable immutable image provenance.

Install `deploy/vuelta-deploy-worker.service` and its timer under a dedicated
unprivileged account. Replace `/srv/projects` in `ReadOnlyPaths` with the exact
workspace parent directories; keep `/var/lib/vuelta` as the only writable
state. The timer runs this one complete operation:

```bash
vuelta --no-input --config /etc/vuelta/config.yaml deploy sync --json
```

For each remote branch head, sync dispatches exactly one central GitHub build
for the exact source repository and commit. After the immutable OCI-labelled
image is ready, the server:

1. checks free memory/disk and the existing proxy network;
2. saves the running immutable digest;
3. starts the candidate through a generated Compose overlay under Vuelta's
   private state directory;
4. waits for Docker/HTTP health;
5. atomically switches the Vuelta gateway and smoke-checks the route;
6. drains the prior web slot and replaces private companions sequentially.

Existing Nginx keeps its stable Docker DNS upstream. Vuelta moves that identity
to its gateway without editing Nginx. Existing Traefik keeps its project
labels; Vuelta creates a separately owned, higher-priority gateway router from
an allowlist of the already-running router's rule, entrypoint, and TLS fields.

Inspect bounded status without printing the protected config or any `.env`:

```bash
systemctl status vuelta-deploy-worker.timer --no-pager
journalctl -u vuelta-deploy-worker.service -n 50 --no-pager
vuelta --config /etc/vuelta/config.yaml deploy status PROJECT
```

Durable SQLite release states include discovery, build, ready, preflight,
candidate health, switched, deployed, blocked, failed, and rolled back. A
repeated timer invocation resumes known state and never dispatches another
build for the same project and source commit.

## Telegram Bridge

The Telegram bridge is optional and is not part of Vuelta core. It shares only
the protected SQLite contract and must not receive a Docker group, project
checkout, GitHub token, GHCR token, or application credentials.

1. Copy `deploy/vuelta-telegram-bridge.env.example` to
   `/etc/vuelta/telegram-bridge.env`, replace its placeholders locally, set
   mode `0600`, and keep it owned by the service account. Never print or commit
   that file.
2. Install `vuelta-telegram-bridge-linux-amd64` as
   `/usr/local/bin/vuelta-telegram-bridge`.
3. Keep `/var/lib/vuelta` and `history.db` owned by the same unprivileged user
   used by Vuelta's state-writing worker. The database remains mode `0600`.
4. Review `deploy/vuelta-telegram-bridge.service`. Its Docker socket and
   project paths are inaccessible, and only `/var/lib/vuelta` is writable.
5. Enable the service only after `vuelta commands consume` is scheduled by a
   separate trusted Vuelta unit. The bridge queues requests but never executes
   them itself.

```bash
systemctl enable --now vuelta-telegram-bridge.service
systemctl status vuelta-telegram-bridge.service --no-pager
journalctl -u vuelta-telegram-bridge.service -n 50 --no-pager
```

The allowed interface is one exact private chat and user. `/status` and
`/details` read only bounded structured events. `/scan`, `/update`, `/deploy`,
and `/rollback` enqueue closed typed requests. Migration buttons are bound to
one delivered Telegram message and one pending approval ID; approval does not
execute a migration or remove the existing deployment block.

To disable Telegram without affecting Vuelta operations:

```bash
systemctl disable --now vuelta-telegram-bridge.service
```

Pending outbox rows remain durable and core scan/update/deploy behavior is
unchanged.

## Rollback

Automatic rollback is the normal path after a candidate health or route smoke
failure. Vuelta restores the saved gateway target and starts the previous
immutable digest if needed. An operator can request the same recorded target:

```bash
vuelta --config /etc/vuelta/config.yaml deploy rollback PROJECT
```

If the previous digest is unavailable or unhealthy, stop further release
synchronization and preserve `/var/lib/vuelta` for investigation. Never use a
mutable tag, `git checkout`, or a server-side build as rollback.

Changed conventional migration paths create a one-time, expiring approval
subject bound to the exact project, commit, image digest, and paths. Approval
alone does not execute repository code: the release remains blocked until a
separately reviewed migration adapter, current backup, proven reversibility,
and data rollback plan exist.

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
