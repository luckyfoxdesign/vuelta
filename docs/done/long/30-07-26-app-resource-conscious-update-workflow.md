**Commits:**
- app `649a725` — "feat: add resource-conscious update workflow"

---
type: task
status: todo
project: app
created: 2026-07-30
area:
  - updates
  - scanning
  - history
  - sqlite
  - github-actions
  - resources
related_code:
  - app/cmd/vuelta/scan.go
  - app/cmd/vuelta/update.go
  - app/internal/config
  - app/internal/ecosystem
  - app/internal/ecosystems
  - app/internal/projectstate
  - app/internal/updatesnapshot
  - app/config.example.yaml
  - app/README.md
  - app/PROJECT_MAP.md
related_docs:
  - docs/product/architecture/ecosystem-adapters.md
  - docs/done/long/15-07-26-app-cli-ux-redesign-c-scan-snapshots.md
  - docs/done/long/15-07-26-app-cli-ux-redesign-d-update.md
  - docs/done/long/14-07-26-app-local-direct-package-updates.md
  - docs/backlog/todo/28-07-26-app-adaptive-scanner-memory-budget.md
  - docs/backlog/todo/30-07-26-app-github-built-blue-green-deploy.md
  - docs/backlog/todo/30-07-26-app-sqlite-telegram-bridge.md
source:
  kind: discussion
---

# Resource-conscious update workflow with GitHub Actions

## Goal

Make dependency updates simple for several projects on a small server:

```text
scheduled read-only scan on the server
→ save version history in Vuelta's SQLite database
→ operator runs `vuelta update PROJECT`
→ GitHub Actions performs the update and tests
→ GitHub creates a reviewable pull request
→ the server does no package installation, testing or image build
```

Vuelta remains the place where the operator sees what is outdated, when a
version first appeared, when it became eligible and when the installed version
actually changed. Heavy mutation and verification move to a GitHub-hosted
runner.

Vuelta does not send Telegram or webhook messages. It writes structured
operation events and notification intents to SQLite. A separate bridge may
present those events and write authorized operator commands back to the queue.

## Current technology and constraints

- Vuelta is a one-shot Go CLI and currently has no application database.
- Managed projects use Docker Compose and a mixture of Node, Python and Docker
  image dependencies. The current adapters cover npm, pnpm, bun, Poetry, uv,
  pip-tools and Docker images.
- PHP/Composer projects remain visible only through supported Docker/image
  checks until a separate Composer adapter exists.
- The production server has limited CPU and memory. It must not install project
  dependencies, resolve lock files, run project tests or build production
  images during an ordinary update.
- GitHub Actions is the execution environment for update jobs. Do not install a
  self-hosted GitHub runner on the production server.

## Operator workflow

```bash
vuelta scan --all
vuelta status
vuelta history api
vuelta update api
vuelta update status api
```

Example:

```text
$ vuelta status

api       3 updates eligible
website   clean
worker    1 major update deferred

$ vuelta update api

Requested GitHub update job:
https://github.com/example/api/actions/runs/123

The server will not modify the project checkout.
```

There is no command that updates every project. Each invocation selects one
configured project by its stable Vuelta name.

## Decisions

### 1. Scan remains local and read-only

The scheduler runs configured projects sequentially. Scan may read manifests,
lock files and approved registry metadata, but it never changes the selected
repository.

Writing scan results to Vuelta's own database does not count as mutating the
project. A failed history write is reported clearly, while the completed scan
result remains available to the current command.

### 2. Update to delayed latest

For each proven direct dependency:

1. ignore prerelease, beta, RC and yanked releases;
2. ignore releases newer than the machine-owned cooldown;
3. select the highest remaining compatible stable version;
4. include patch and minor changes in the routine update;
5. show major or unknown changes, but defer them unless explicitly requested.

The initial cooldown is 14 days. Project-owned configuration cannot silently
shorten it.

A structured high or critical vulnerability may use a separate reviewed
security policy. A security fix crossing a major boundary still requires
explicit approval.

Only direct dependencies enter an update request. Transitive dependencies stay
visible in status and are resolved by the package manager from the selected
direct changes.

### 3. Keep history in a separate SQLite database

Add one machine-owned SQLite database for Vuelta. It is not stored inside any
managed project and is never committed to Git.

Use Go's `database/sql` with a maintained pure-Go SQLite driver so existing
CGO-free Linux and macOS builds continue to work.

The database records:

- configured project identity;
- scan start and completion time in UTC;
- ecosystem, dependency name and direct/transitive classification;
- current declared and resolved versions;
- newest observed stable version;
- upstream publication time when authoritative metadata provides it;
- first time Vuelta observed that version;
- time the version becomes eligible under the cooldown;
- first and last time the current state was seen;
- a version-change event only when the installed/resolved version changes;
- GitHub update job ID, URL, requested commit, status and timestamps;
- the resulting branch or pull request when GitHub returns it.

Conceptual tables:

```text
projects
scan_runs
dependency_state
dependency_version_events
update_jobs
operations
operation_events
notification_outbox
approval_requests
operator_commands
schema_migrations
```

Repeated identical scans update `last_seen_at`; they do not append an
unbounded duplicate event for every package. All timestamps are stored in UTC
and rendered in the operator's local timezone.

The database must:

- use explicit schema migrations and a schema version;
- allow only one bounded writer transaction at a time;
- use restrictive file and directory permissions;
- never store tokens, environment values, project file contents, diffs or raw
  command output;
- fail safely on corruption or unsupported schema instead of silently
  recreating and losing history.

An operation and its outgoing notification intent are committed in the same
SQLite transaction. This prevents a successful or failed operation from
becoming invisible merely because an external notification process was down.

`notification_outbox` contains only a typed event ID and an already redacted,
bounded summary. It contains no Telegram chat ID, bot token, transport-specific
message ID or arbitrary message template.

### 4. `vuelta update` dispatches GitHub Actions

For a configured GitHub repository, `vuelta update PROJECT`:

1. selects the latest successful scan for the exact project and base commit;
2. shows routine and deferred candidates;
3. asks for confirmation;
4. calls the repository's allowlisted `workflow_dispatch` workflow;
5. records the returned GitHub run ID and URL in SQLite;
6. exits without changing the server checkout.

The server credential is limited to the exact repositories and the minimum
Actions permissions needed to dispatch and inspect runs. Its value is never
stored in SQLite or printed.

The request contains identifiers and policy inputs only. It does not contain
project files, secrets or executable shell text.

### 5. GitHub performs mutation and verification

Each managed repository contains a small, versioned
`.github/workflows/vuelta-update.yml` wrapper. It uses a GitHub-hosted runner
and the same pinned Vuelta update engine.

The workflow:

1. checks out the exact requested base commit;
2. reruns candidate discovery in the fresh runner so it does not trust stale
   server metadata;
3. applies the same 14-day, stable-only and direct-dependency policy;
4. updates all routine candidates for one package manager in one resolution;
5. validates allowed changed paths and manifest/lock consistency;
6. runs dependency security checks and the repository's normal tests;
7. creates one branch and pull request only after all checks pass;
8. returns a bounded structured result that Vuelta can display later.

The workflow has no production-server credentials and cannot deploy.
Repository permissions are limited to the contents and pull-request operations
required for the update branch.

GitHub concurrency prevents two update workflows for the same repository from
running at once.

### 6. Status synchronizes results without callbacks

The first version does not expose a webhook on the server.

`vuelta status`, `vuelta update status PROJECT`, or the next scheduled scan may
query GitHub for known unfinished job IDs and update their SQLite rows. A
temporary GitHub outage leaves the last known state visible as stale; it does
not erase history or repeat an update.

After the pull request is merged, the next scan observes the changed installed
versions and writes the corresponding version-change events.

Every state transition also appends an `operation_event` and, when operator
attention is useful, one idempotent `notification_outbox` row. Notification
delivery failure never repeats a scan, GitHub dispatch or update.

### 7. Telegram and other transports stay outside Vuelta

Core scan and update code never calls Telegram, formats Telegram buttons,
stores Telegram delivery state or reads free-form chat messages.

An external bridge is allowed to:

- read committed outbox rows;
- mark a delivery attempt through the narrow database contract;
- read safe operation summaries;
- write an allowlisted typed operator command such as
  `request_update(project_id)`.

The bridge cannot write operation results, candidate versions or GitHub job
status. Vuelta remains the only authority for those fields and validates every
queued command before acting.

The bridge is specified separately in:

`docs/backlog/todo/30-07-26-app-sqlite-telegram-bridge.md`.

### 8. Update is not deployment

Merging an update pull request may produce a deployable image through the
separate release workflow, but the update command never restarts services.

Deployment is specified in:

`docs/backlog/todo/30-07-26-app-github-built-blue-green-deploy.md`.

## Implementation steps

1. Add the machine-owned history store, pure-Go SQLite dependency, schema
   migrations, operation event/outbox tables and bounded transactional
   repository APIs.
2. Extend normalized candidates with direct ownership, version class,
   publication time, first-seen time and effective eligibility time.
3. Persist scan runs, current dependency state and deduplicated version events
   without changing project-local snapshot security.
4. Implement delayed-latest selection for direct dependencies and preserve
   explicit major deferral.
5. Add GitHub repository/workflow configuration and a narrow Actions API client
   for dispatching and reading only known runs.
6. Change the normal `update` path from server-side mutation to confirmed
   GitHub dispatch. Keep any temporary compatibility path explicit and do not
   maintain two silent defaults.
7. Define the versioned update workflow contract and add a reusable example
   wrapper for managed repositories.
8. Add `status`, `history` and update-job synchronization views for humans and
   stable JSON output.
9. Add typed operator-command consumption for update requests; reject unknown,
   stale, duplicate or unauthorized queue records without invoking a shell.
10. Add tests for SQLite migrations, event/outbox atomicity, event
    deduplication, timezones, concurrent writers, cooldown boundaries,
    direct/transitive handling, command consumption, dispatch,
    synchronization, retries and GitHub failure modes.
11. Update configuration examples, CLI help, README, project map and stable
    architecture documentation.

## Definition of done

- [ ] Scheduled scan remains read-only for every managed repository.
- [ ] Scan runs sequentially and stays within fixed machine resource limits.
- [ ] A separate SQLite database records scan times, observed versions,
      eligibility times and actual installed-version changes.
- [ ] Identical scans do not create duplicate version-change events.
- [ ] Routine targets are direct stable patch/minor releases at least 14 days
      old.
- [ ] Major, unknown, prerelease and yanked releases cannot silently enter a
      routine update.
- [ ] `vuelta update PROJECT` asks for confirmation, dispatches one GitHub
      workflow and returns its URL.
- [ ] The normal update command does not mutate the server checkout or run a
      project package manager, test suite or image build on the server.
- [ ] GitHub revalidates policy, performs one batched resolution, runs security
      and project checks, and opens a pull request only on success.
- [ ] No GitHub update workflow can deploy or access production credentials.
- [ ] Status synchronization is retryable and cannot duplicate update jobs.
- [ ] Every useful state transition is stored as a typed operation event; an
      outbox row is atomic with the event that created it.
- [ ] Vuelta does not call Telegram/webhook APIs or store transport-specific
      delivery state.
- [ ] Typed queued update commands receive the same confirmation, snapshot and
      policy checks as direct CLI requests.
- [ ] Database and JSON outputs contain no secrets, raw logs or project file
      contents.
- [ ] Docker test, race and lint checks pass.

## Out of scope

- Updating all projects with one command.
- Arbitrary per-package version selection.
- A resident Vuelta daemon or general job queue.
- A self-hosted GitHub runner on the production server.
- LLM-based code repair.
- Automatic pull-request merge.
- Service restart or production deployment.
- Telegram API integration inside Vuelta core.
- Free-form chat text or arbitrary shell commands as queue payloads.
- Adding a Composer adapter.
- Replacing SQLite with a network database.

## Migration notes

- Existing project-local snapshots may expire normally. SQLite becomes the
  durable fleet history; snapshots remain short-lived execution inputs.
- The existing local mutation pipeline must not remain the undocumented
  default after GitHub dispatch is enabled. Any retained fallback is explicit,
  separately named and disabled in unattended server workflows.
- Existing scheduler examples continue to schedule scan only.
- Existing `min_release_age` values migrate to the machine-owned cooldown;
  values below the safe default require explicit review.
- The adaptive scanner-memory task remains separate.

[Short summary](../short/30-07-26-app-resource-conscious-update-workflow.md)
