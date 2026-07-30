---
type: task
status: todo
project: app
created: 2026-07-30
area:
  - deployment
  - github-actions
  - ghcr
  - docker-compose
  - traefik
  - rollback
  - sqlite
related_code:
  - app/cmd/vuelta
  - app/internal/config
  - app/internal/dockerexec
  - app/internal/projectstate
  - app/config.example.yaml
  - app/deploy
  - app/README.md
  - app/PROJECT_MAP.md
related_docs:
  - docs/runbook-prod.md
  - docs/done/long/30-07-26-app-resource-conscious-update-workflow.md
  - docs/backlog/todo/30-07-26-app-sqlite-telegram-bridge.md
source:
  kind: discussion
---

# GitHub-built blue-green deployment

## Goal

Deploy new project versions without building on the production server and
without intentionally interrupting traffic:

```text
merge to the production branch
→ GitHub Actions tests and builds the Docker image
→ GitHub pushes the image to GHCR
→ the Vuelta timer finds the successful release
→ Vuelta pulls the exact image digest
→ Vuelta starts the new container beside the old one
→ health check passes
→ Traefik switches traffic to the new container
→ Vuelta stops the old container
```

If any check fails before or after the traffic switch, Vuelta keeps or restores
the previous version.

This is a personal-server deployment workflow, not a general deployment
platform.

Vuelta records every state transition and approval request in SQLite. It never
sends Telegram messages itself. A separate bridge turns database events into
messages and writes authorized decisions back to the queue.

## Current production context

- Projects run with Docker Compose on one server.
- Central Traefik 3 routes application containers through the external
  `traefik-public` Docker network and watches Docker labels.
- Traefik accesses Docker through the existing read-only socket proxy.
- The project fleet includes Astro/Node, Python/FastAPI and PHP services.
- `shoper` and `paceme` use SQLite. `shoper` has versioned SQL migrations.
- Vuelta is a one-shot Go CLI. The current tracked build has no production
  deploy worker; the existing runbook describes a more complex future signed
  delivery design.

## Operator workflow

```bash
vuelta deploy sync
vuelta deploy plan api
vuelta deploy api
vuelta deploy status api
vuelta deploy rollback api
```

`vuelta deploy sync` is run periodically by the existing external scheduler.
It automatically deploys ordinary releases and records releases that require
manual attention.

Example of an automatically accepted release:

```text
$ vuelta deploy sync

Candidate:
  commit:  72d4c8a
  image:   ghcr.io/example/api@sha256:...
  checks:  GitHub release workflow passed
  database migrations: none detected

Starting automatic blue-green deployment...
```

`vuelta deploy PROJECT` remains available for an explicit retry or a reviewed
manual release. It is not required for an ordinary release.

## Decisions

### 1. GitHub does all heavy release work

The managed repository has a versioned release workflow triggered after merge
to its configured production branch.

On a GitHub-hosted runner it:

1. checks out the exact commit;
2. runs the repository's tests and security checks;
3. builds the production Docker image once;
4. labels it with the source repository and full commit SHA;
5. pushes it to the allowlisted GHCR repository using a commit-based tag;
6. reports the immutable image digest.

The production server never builds the image and never runs a self-hosted
GitHub runner.

### 2. The server pulls releases on a timer

GitHub does not SSH into production and the production server exposes no new
webhook.

The external scheduler periodically runs `vuelta deploy sync`. For each
project with automatic deployment enabled, it:

1. queries the configured GitHub repository for the newest successful release
   workflow on the production branch;
2. reads its exact commit SHA;
3. resolves the corresponding allowlisted GHCR image;
4. pulls it and records the immutable digest;
5. verifies the image source/revision labels match the repository and commit;
6. automatically deploys it when all ordinary-release gates pass.

If no new release exists, the command exits without starting containers. A
known failed, blocked or already deployed candidate is not retried on every
timer run.

This keeps production credentials off GitHub-hosted runners. The server uses
read-only GitHub metadata and GHCR package credentials wherever possible.

Mutable `latest` is never a deployment identity or rollback target.

`vuelta deploy plan PROJECT` shows what would happen without changing
production. `vuelta deploy PROJECT` explicitly retries or deploys one reviewed
candidate outside the normal timer run.

The same actions may be requested through typed `operator_commands` rows. The
deploy worker validates them exactly like CLI input; it never executes command
text supplied by an external interface.

### 3. One deployment at a time

Only one Vuelta deployment may run on the server, even for different projects.

Before starting a second application container, preflight checks:

- required Docker and Traefik networks exist;
- the old container and its exact image digest are known;
- the candidate image is already pulled;
- enough memory and disk remain for the short overlap;
- required health and smoke-check configuration is present;
- no unresolved previous deployment or rollback exists.

If the server cannot temporarily run both versions, Vuelta stops before
changing the running service. Zero downtime cannot be promised without this
overlap.

### 4. Blue-green container slots

Each onboarded web service declares a fixed blue-green deployment contract:

- fixed Compose file and service;
- internal container port;
- Docker healthcheck;
- Traefik host/router identity;
- external `traefik-public` network;
- private application networks and persistent volumes;
- graceful shutdown timeout;
- health and public smoke URLs.

The deployment adapter owns two fixed logical slots, `blue` and `green`.

The inactive candidate:

1. starts without receiving public traffic;
2. joins the same private networks and approved persistent resources;
3. passes its Docker healthcheck;
4. is then exposed through the reviewed Traefik slot-switch contract;
5. passes a public HTTPS smoke check;
6. becomes current only after both checks succeed.

The previous slot stays running during the switch and a short drain period.
Vuelta then sends graceful termination and waits for the configured timeout.

The exact Traefik switch mechanism must be validated against the existing
Docker provider before production use. It must use fixed generated router and
service fields, never arbitrary shell commands or unreviewed project-provided
labels. Any required change to the external `traefik-apps` repository is a
separate prerequisite and must preserve its HTTPS, middleware and read-only
socket-proxy security.

### 5. Health failure rolls back

Before the traffic switch, failure simply removes the inactive candidate and
leaves the old slot untouched.

After the switch, a failed public smoke check:

1. routes traffic back to the previous slot;
2. checks the previous public endpoint;
3. records `rolled_back`;
4. stops and removes only the failed Vuelta-owned candidate container.

Rollback always uses the recorded previous digest. It does not rebuild, use
`latest`, run `git checkout` or guess a tag.

### 6. Database changes stop automatic deployment

The current fleet includes SQLite-backed applications and at least one project
with SQL migration files. A candidate container must not silently change the
production database while the old version is still serving traffic.

Each project declares reviewed migration paths and one mode:

```text
none
manual
```

For the first version:

- `none` means the release has no database migration step;
- `manual` means Vuelta compares the deployed and candidate commits;
- if a configured migration path changed, deployment stops before the
  candidate receives the production database;
- Vuelta atomically records the blocked operation, exact project, commit,
  candidate digest, changed migration paths and an expiring approval request;
- the blocked candidate is shown by `vuelta status`, creates one outbox event
  and is never silently retried by the timer;
- an external interface may approve or reject only by writing a typed decision
  bound to that exact approval ID;
- approval is accepted only from the configured operator identity, before
  expiry, and only while the project, commit, digest and migration set still
  match;
- an accepted decision permits only the reviewed migration workflow configured
  for that project; it never turns chat text into a shell command;
- unattended or arbitrary migration execution is not supported; after exact
  approval, Vuelta may run only the project's preconfigured reviewed migration
  workflow with its backup and compatibility gates;
- projects that auto-migrate at application startup are not eligible for
  unattended blue-green deployment until that behavior is separated.

The deploy plan names the changed migration paths but never reads or logs
database contents.

Approval does not make an incompatible migration zero-downtime. If the
reviewed migration plan requires maintenance or cannot prove compatibility
with both application slots, the approval screen and stored plan must say so
and Vuelta must not claim a zero-downtime result.

### 7. Record release history in Vuelta SQLite

Reuse the machine-owned SQLite history database introduced by the update task.

Record:

- project;
- GitHub workflow and commit SHA;
- candidate and previous image digests;
- request, start, switch, completion and rollback timestamps in UTC;
- health and smoke result categories;
- final state: `healthy`, `failed` or `rolled_back`;
- which slot is current.

Do not store tokens, environment values, raw container inspection, application
logs or database contents.

Each stage appends a typed `operation_event`. Important transitions also append
one idempotent `notification_outbox` row in the same transaction:

```text
release discovered
deploy started
migration approval required
traffic switched
deploy healthy
deploy failed
rollback started
rollback completed
```

Notification delivery never owns deployment state and can never cause a stage
to run twice.

### 8. Telegram and other interfaces are replaceable

Vuelta owns operation state, approvals and command validation but no Telegram
transport.

The external bridge:

- reads safe outbox events;
- shows status and approval controls;
- writes an opaque one-time approval decision or allowlisted command;
- cannot modify deploy state, image digests or migration paths;
- has no Docker, GitHub or GHCR deployment credentials.

Raw application, test and container logs stay in protected bounded local
storage. SQLite stores safe structured events and optional redacted excerpts,
not an unlimited copy of raw logs.

The bridge is specified in:

`docs/backlog/todo/30-07-26-app-sqlite-telegram-bridge.md`.

### 9. Keep the delivery contract small

The first version trusts:

- authenticated GitHub API metadata;
- the allowlisted GHCR repository;
- the exact resolved digest;
- verified OCI source and revision labels;
- the locally reviewed project deployment configuration.

Do not implement a signed queue, signed annotated tags, a signing-key hierarchy
or a general remote worker protocol in this task. Revisit additional signing
only if the personal-server threat model produces a concrete need.

## Implementation steps

1. Add the deployment configuration schema and fail-closed validation for
   repository, workflow, production branch, GHCR repository, Compose service,
   health checks, Traefik routing and migration paths.
2. Define a small reusable GitHub release workflow contract and example wrapper
   that tests, builds and publishes a commit-labelled image with its digest.
3. Add narrow GitHub release-run lookup and GHCR digest resolution without
   accepting arbitrary repositories, workflows, tags or registry hosts.
4. Add idempotent `deploy sync`, `deploy plan`, `deploy`, `deploy status` and
   `deploy rollback` commands with one global cross-process deployment lock.
5. Implement resource preflight, exact-digest pull and blue-green slot
   lifecycle using fixed Docker operations and Vuelta ownership labels.
6. Implement and integration-test the Traefik traffic switch against the
   existing Docker-provider topology before enabling production deployment.
7. Add Docker health, public smoke, graceful drain and automatic rollback
   state transitions.
8. Detect configured migration-path changes between deployed and candidate
   commits, create an exact expiring approval request and stop before database
   access.
9. Persist deploy state and deduplicated history in SQLite so interrupted runs
   can recover or roll back safely.
10. Consume only typed, authorized and exact-bound approval/command rows;
    reject stale, duplicate, mismatched and unknown records.
11. Append operation events and notification outbox rows atomically without
    coupling delivery success to deploy execution.
12. Add unit, integration and production-like acceptance coverage, then update
    README, project map, configuration examples and the production runbook.

## Definition of done

- [ ] Tests and the production image build run on a GitHub-hosted runner.
- [ ] GitHub publishes a commit-labelled image to the allowlisted GHCR
      repository and exposes its immutable digest.
- [ ] The production server does not build images or run project test suites.
- [ ] Deploy selects only a successful configured-branch workflow and verifies
      the exact repository, commit and image digest.
- [ ] The scheduler automatically deploys a new ordinary release without
      requiring an operator command or GitHub access to the server.
- [ ] Repeated timer runs are idempotent and do not redeploy known candidates.
- [ ] The operator can inspect the complete plan before an explicit retry or
      manual release.
- [ ] Only one deployment can run at a time.
- [ ] Resource preflight fails before changing service state when two-container
      overlap is unsafe.
- [ ] The old slot serves traffic until the new slot is healthy.
- [ ] Traefik switches only after the candidate healthcheck passes.
- [ ] A public smoke failure automatically restores the previous healthy slot.
- [ ] Rollback uses the recorded immutable previous digest.
- [ ] Changed migration paths stop deployment before the candidate can mutate
      the production database.
- [ ] A migration approval is one-time, expires, and is bound to the exact
      project, commit, digest and migration set.
- [ ] Approval can select only a reviewed migration workflow; it cannot carry
      shell text or bypass compatibility/backup gates.
- [ ] Interrupted deployment state can be inspected and safely recovered.
- [ ] SQLite records commit, digest, timestamps and final deploy state without
      secrets or raw logs.
- [ ] Deploy stages and their outbox events are committed atomically, while
      notification failures cannot repeat deployment work.
- [ ] Vuelta contains no Telegram client or transport-specific state.
- [ ] No GitHub-hosted runner has production SSH or application credentials.
- [ ] Docker test, race and lint checks pass, plus a production-like
      blue-green/rollback acceptance test with Traefik.

## Out of scope

- GitHub SSH access to the production server.
- A self-hosted runner on production.
- Building images on production.
- Unattended or arbitrary database migrations.
- Multi-server orchestration, Kubernetes or Docker Swarm.
- Canary percentages or gradual fleet rollout.
- Deploying every project with one command.
- LLM-based deployment decisions.
- Signed delivery queues and general PKI.
- Telegram API calls inside Vuelta core.
- Unlimited raw logs in SQLite or Telegram.

## Dependencies and rollout

1. Complete the SQLite/history foundation from the update task.
2. Prove GitHub release build and exact GHCR digest selection.
3. Prove blue-green switching with a disposable test service connected to the
   existing Traefik topology.
4. Onboard one stateless project first.
5. Onboard SQLite-backed projects only after startup migrations are separated
   or explicitly proven absent for the candidate.
6. Keep the existing manual deployment runbook as the fallback until several
   successful deploy and rollback exercises are recorded.
