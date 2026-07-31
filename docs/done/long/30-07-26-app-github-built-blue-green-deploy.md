**Commits:**
- app `92a1f7d` — "feat: add zero-edit blue-green deployment"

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
→ Vuelta finds the exact configured branch commit
→ one central Vuelta GitHub workflow verifies that SHA's existing CI checks
→ GitHub Actions checks out and builds the Docker image
→ GitHub pushes the image to GHCR
→ the Vuelta timer finds the successful release
→ Vuelta pulls the exact image digest
→ Vuelta starts the new container beside the old one
→ health check passes
→ Vuelta switches its gateway behind the existing Nginx or Traefik route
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
- Existing environments use either central Traefik or Nginx with Docker DNS
  upstreams; both remain unchanged.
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

`vuelta deploy PROJECT` remains available to run the same synchronization for
one project. It does not add a separate onboarding or release-authoring step
and is not required for an ordinary release.

## Decisions

### 1. GitHub does all heavy release work without project onboarding changes

Managed repositories do not add Vuelta workflow files, deployment manifests,
Compose overrides, labels or proxy configuration. One central, Vuelta-owned
release workflow is dispatched with an allowlisted source repository, exact
commit and a bounded build contract derived by Vuelta.

On a GitHub-hosted runner it:

1. requires at least one completed successful check for the exact source SHA;
2. checks out the exact commit from the allowlisted source repository;
3. builds the production Docker image once without source or registry tokens;
4. labels it with the source repository and full commit SHA;
5. pushes it to the allowlisted GHCR repository using a commit-based tag;
6. reports the immutable image digest.

The production server never builds the image and never runs a self-hosted
GitHub runner. Project code runs before registry credentials are made
available; publication pushes only the already-built image.

### 2. The server pulls releases on a timer

GitHub does not SSH into production and the production server exposes no new
webhook.

The external scheduler periodically runs `vuelta deploy sync`. For each
project with automatic deployment enabled, it:

1. queries the configured GitHub production branch for its exact head SHA;
2. derives and fingerprints the current deployment contract without changing
   the project;
3. dispatches or synchronizes the one central release workflow for that SHA;
4. resolves the corresponding allowlisted GHCR image;
5. pulls it and records the immutable digest;
6. verifies the image source/revision labels match the repository and commit;
7. automatically deploys it when all ordinary-release gates pass.

If no new release exists, the command exits without starting containers. A
known failed, blocked or already deployed candidate is not retried on every
timer run.

This keeps production credentials off GitHub-hosted runners. The server uses
read-only GitHub metadata and GHCR package credentials wherever possible.

Mutable `latest` is never a deployment identity or rollback target.

`vuelta deploy plan PROJECT` shows the derived contract without changing
production. `vuelta deploy PROJECT` runs the same state reconciliation for one
project outside the normal timer run.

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

### 4. Blue-green container slots are discovered, not declared by projects

For every exact machine-configured `workspaces[]` root, Vuelta read-only
discovers the existing Git, Compose and running Docker topology. It stores the
derived contract and its fingerprint only in machine-owned state. It never
writes `.vuelta` deployment files, workflow files, Compose overrides or proxy
settings into the project.

The derived contract includes:

- fixed Compose file and service;
- internal container port;
- Docker healthcheck;
- the existing external proxy network and current routing mechanism;
- private application networks and persistent volumes;
- graceful shutdown timeout;
- health identity and a gateway route smoke target.

The deployment adapter owns two fixed logical slots, `blue` and `green`.

Generated runtime overlays live under Vuelta's protected state directory.
Docker Compose itself resolves the project's existing `env_file`; Vuelta does
not read, copy or persist environment values.

The inactive candidate:

1. starts without receiving public traffic;
2. joins the same private networks and approved persistent resources;
3. passes its Docker healthcheck;
4. is then exposed through a Vuelta-owned stable gateway;
5. passes a gateway route smoke check;
6. becomes current only after both checks succeed.

The previous slot stays running during the switch and a short drain period.
Vuelta then sends graceful termination and waits for the configured timeout.

Existing Nginx keeps its current Docker upstream name; on first adoption Vuelta
places the gateway behind that name at runtime. Existing Traefik configuration
also remains untouched: Vuelta creates a higher-priority, fixed generated
router for the gateway by copying only reviewed routing fields. Unsupported or
ambiguous topologies fail closed. Neither path accepts arbitrary labels,
commands or project-provided executable deployment text.

### 5. Health failure rolls back

Before the traffic switch, failure simply removes the inactive candidate and
leaves the old slot untouched.

After the switch, a failed route smoke check:

1. routes traffic back to the previous slot;
2. checks the previous gateway route;
3. records `rolled_back`;
4. stops and removes only the failed Vuelta-owned candidate container.

Rollback always uses the recorded previous digest. It does not rebuild, use
`latest`, run `git checkout` or guess a tag.

### 6. Database changes stop automatic deployment

The current fleet includes SQLite-backed applications and at least one project
with SQL migration files. A candidate container must not silently change the
production database while the old version is still serving traffic.

Vuelta discovers conventional migration directories without adding a
project-owned deploy policy. For the first version:

- no discovered migration path means the release has no automatic migration
  step;
- when a discovered migration path exists, Vuelta compares the deployed and
  candidate commits;
- if a discovered migration path changed, deployment stops before the
  candidate receives the production database;
- Vuelta atomically records the blocked operation, exact project, commit,
  candidate digest, changed migration paths and an expiring approval request;
- the blocked candidate is shown by `vuelta status`, creates one outbox event
  and is never silently retried by the timer;
- an external interface may approve or reject only by writing a typed decision
  bound to that exact approval ID;
- approval records an authenticated decision before expiry and only for the
  exact project, commit, digest and migration set;
- an accepted decision never turns chat text into a shell command;
- unattended or arbitrary migration execution is not supported; until a
  separately reviewed machine-owned migration adapter with backup and
  compatibility gates exists, the approved release remains blocked;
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
- final state: `deployed`, `failed` or `rolled_back`;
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
deploy completed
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
- the machine-derived, fingerprinted deployment contract.

Do not implement a signed queue, signed annotated tags, a signing-key hierarchy
or a general remote worker protocol in this task. Revisit additional signing
only if the personal-server threat model produces a concrete need.

## Implementation steps

1. Add automatic read-only deployment discovery for configured workspaces and
   persist the derived contract/fingerprint only in machine-owned SQLite.
2. Define one central GitHub release workflow that verifies the exact source
   commit's existing CI checks, then checks out, builds and publishes it
   without a project wrapper.
3. Add narrow GitHub release-run lookup and GHCR digest resolution without
   accepting arbitrary repositories, workflows, tags or registry hosts.
4. Add idempotent `deploy sync`, `deploy plan`, `deploy`, `deploy status` and
   `deploy rollback` commands with one global cross-process deployment lock.
5. Implement resource preflight, exact-digest pull, machine-owned Compose
   overlays and blue-green slot lifecycle using fixed Docker operations and
   Vuelta ownership labels.
6. Implement and integration-test the stable gateway with existing Nginx
   Docker upstreams and reviewed generated Traefik routing.
7. Add Docker health, gateway route smoke, graceful drain and automatic rollback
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

- [ ] The exact source commit's existing CI check suite and the production
      image build pass through the central Vuelta workflow on a GitHub-hosted
      runner.
- [x] Managed repositories require no Vuelta workflow, deploy config, Compose
      edits, Nginx edits or Traefik edits.
- [x] Discovery and generated overlays never write into managed repositories.
- [x] GitHub publishes a commit-labelled image to the allowlisted GHCR
      repository and exposes its immutable digest.
- [x] The production server does not build images or run project test suites.
- [x] Deploy selects only a successful configured-branch workflow and verifies
      the exact repository, commit and image digest.
- [x] The scheduler automatically deploys a new ordinary release without
      requiring an operator command or GitHub access to the server.
- [x] Repeated timer runs are idempotent and do not redeploy known candidates.
- [x] The operator can inspect the complete plan before one-project
      reconciliation or migration approval.
- [x] Only one deployment can run at a time.
- [x] Resource preflight fails before changing service state when two-container
      overlap is unsafe.
- [x] The old slot serves traffic until the new slot is healthy.
- [x] Existing Nginx or Traefik traffic switches only after the candidate
      healthcheck passes.
- [x] A gateway route smoke failure automatically restores the previous
      healthy slot.
- [x] Rollback uses the recorded immutable previous digest.
- [x] Changed migration paths stop deployment before the candidate can mutate
      the production database.
- [x] A migration approval is one-time, expires, and is bound to the exact
      project, commit, digest and migration set.
- [x] Approval cannot carry shell text or bypass compatibility/backup gates;
      without a reviewed migration adapter the release stays blocked.
- [x] Interrupted deployment state can be inspected and safely recovered.
- [x] SQLite records commit, digest, timestamps and final deploy state without
      secrets or raw logs.
- [x] Deploy stages and their outbox events are committed atomically, while
      notification failures cannot repeat deployment work.
- [x] Vuelta contains no Telegram client or transport-specific state.
- [x] No GitHub-hosted runner has production SSH or application credentials.
- [ ] Docker test, race and lint checks pass, plus a production-like
      blue-green/rollback acceptance test with Traefik.

## Out of scope

- GitHub SSH access to the production server.
- A self-hosted runner on production.
- Building images on production.
- Unattended or arbitrary database migrations.
- Multi-server orchestration, Kubernetes or Docker Swarm.
- Canary percentages or gradual fleet rollout.
- Claiming support for every possible project topology.
- LLM-based deployment decisions.
- Signed delivery queues and general PKI.
- Telegram API calls inside Vuelta core.
- Unlimited raw logs in SQLite or Telegram.

## Dependencies and rollout

1. Complete the SQLite/history foundation from the update task.
2. Prove GitHub release build and exact GHCR digest selection.
3. Prove blue-green switching with a disposable test service connected to the
   existing Traefik topology.
4. Adopt one stateless project first without adding Vuelta files to it.
5. Adopt SQLite-backed projects only after startup migrations are separated
   or explicitly proven absent for the candidate.
6. Keep the existing manual deployment runbook as the fallback until several
   successful deploy and rollback exercises are recorded.

[Short summary](../short/30-07-26-app-github-built-blue-green-deploy.md)
