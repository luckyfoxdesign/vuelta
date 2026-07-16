**Commits:**
- app `ba99174` — "feat: migrate scheduler to explicit cli workflow"

---
type: task
status: done
project: app
created: 2026-07-15
area:
  - cli
  - migration
  - operations
  - documentation
related_code:
  - app/cmd/vuelta/main.go
  - app/cmd/vuelta/main_test.go
  - app/deploy/vuelta.service
  - app/deploy/vuelta.timer
  - app/deploy/com.vuelta.schedule.plist
  - app/deploy/vuelta-deploy-worker.service
  - app/deploy/vuelta-deploy-worker.timer
  - app/README.md
  - app/CLAUDE.md
  - app/PROJECT_MAP.md
related_docs:
  - docs/ideas/app-cli-ux-redesign.md
  - docs/runbook-local.md
  - docs/runbook-prod.md
---

# CLI UX redesign E — migrate automation and remove legacy CLI

**Status:** done
**Last checked:** 2026-07-16

## Goal

Migrate launchd/systemd automation to the explicit
`scan --json` → `update --yes --json` workflow, then remove `run` and the
superseded package command forms without leaving stale units or documentation.

## Context

Depends on tasks A–D. This is deliberately the final task: legacy commands
remain available until their real consumers have been migrated and verified.

The scheduler stays outside the `vuelta` CLI. Multi-project orchestration must
parse the stable JSON envelope, apply one snapshot at a time, continue or stop
according to an explicit policy, and aggregate failures. It must never parse
human-readable output or reintroduce a hidden `run` subcommand.

Known consumers include:

- `deploy/vuelta.service`, currently invoking `/usr/local/bin/vuelta run`;
- `deploy/vuelta.timer`, which triggers that service;
- `deploy/com.vuelta.run.plist`;
- deploy-worker units and any scripts referencing renamed flags or commands.

## Dependencies

- `15-07-26-app-cli-ux-redesign-a-parser.md`
- `15-07-26-app-cli-ux-redesign-b-project-config.md`
- `15-07-26-app-cli-ux-redesign-c-scan-snapshots.md`
- `15-07-26-app-cli-ux-redesign-d-update.md`

## Stable State After Merge

- Only the new CLI surface remains.
- All checked-in scheduler examples use the two-step JSON workflow.
- No production example, runbook, project map, or help text invokes a removed
  command or flag.

## Implementation Steps

1. Search `app` explicitly for `vuelta run`, `package scan`, `package update`,
   `package local`, `--skip-packages`, `--skip-vulnerabilities`, and
   `--json-logs`; classify every consumer before changing it.
2. Implement a reviewed external orchestration helper suitable for the checked-
   in launchd/systemd examples. It must consume JSON structurally, select only
   `status: ready`, call one `update --yes --json SNAPSHOT_ID` at a time, and
   aggregate scan/update failures without shell evaluation of result fields.
3. Define and test orchestration policy for clean projects, scan partial
   failures, findings-only exit code 5, update failures, cancellation, and
   continuation across independent projects.
4. Migrate `vuelta.service`, `vuelta.timer`, `com.vuelta.run.plist`, and any
   affected deploy-worker examples to the new helper and command surface.
5. Preserve logging requirements separately from stdout JSON. Remove
   `--json-logs`; if file logging remains necessary, give it a distinct
   explicit interface and do not mix it with machine-result output.
6. Remove supported routing, help, and tests for `run`, `package scan`,
   `package update`, `package local scan`, and `package local update`.
7. Remove `--skip-packages`, `--skip-vulnerabilities`, `--json-logs`, and any
   now-dead compatibility parsing.
8. Update `app/README.md`, `app/CLAUDE.md`, `app/PROJECT_MAP.md`, local and
   production runbooks, examples, and help to the final command tree.
9. Regenerate repo maps with the configured scripts and review the outgoing
   diff for stale commands, debug output, and sensitive data.
10. Add acceptance coverage that runs the scheduler helper against deterministic
    fixtures and verifies one scan, per-snapshot updates, JSON-only parsing,
    failure aggregation, and no hidden batch apply.

## Definition Of Done

- [x] Checked-in launchd/systemd flows no longer invoke `vuelta run`.
- [x] Automation consumes only stable JSON fields and never parses human output.
- [x] Each update invocation receives exactly one snapshot ID and `--yes`.
- [x] Partial scan and update failures produce a correct aggregate non-zero
  result without losing successful independent updates.
- [x] Exit code 5 findings are handled according to the documented scheduler
  policy and are not mistaken for an execution crash.
- [x] `run`, legacy `package ...` forms, dual-skip flags, and `--json-logs` are
  absent from supported CLI routing and help.
- [x] All units, runbooks, README, `CLAUDE.md`, and `PROJECT_MAP.md` describe the
  final two-step workflow.
- [x] Explicit searches find removed forms only in archived history or migration
  documentation where intentional.
- [x] Production-like pre-deploy checks from `docs/runbook-prod.md` pass for the
  scheduler changes.
- [x] `docker compose run --rm test`, `race`, and `lint` pass.

## Out Of Scope

- Reintroducing batch apply or a replacement `run` subcommand.
- Changing `deploy enqueue` or `deploy worker` protocol/security behavior.
- Firewall, TLS, SSH, user-account, or server environment changes.
- Deploying the migration to a server; this task prepares and verifies the
  checked-in implementation only.

## Related

- Source contract: `docs/ideas/app-cli-ux-redesign.md`
- Previous task: `docs/backlog/todo/15-07-26-app-cli-ux-redesign-d-update.md`

[Short summary](../short/15-07-26-app-cli-ux-redesign-e-migration.md)
