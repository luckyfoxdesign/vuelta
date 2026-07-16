**Commits:**
- app `0325b8b` — "feat: add deliberate snapshot updates"

---
type: task
status: done
project: app
created: 2026-07-15
area:
  - cli
  - updates
  - security
related_code:
  - app/cmd/vuelta/main.go
  - app/cmd/vuelta/main_test.go
  - app/internal/updatesnapshot
  - app/internal/localupdate
  - app/internal/pipeline
  - app/internal/updater
  - app/internal/sandbox
  - app/internal/testrunner
  - app/internal/gitops
  - app/internal/egress
  - app/AGENTS.md
  - app/PROJECT_MAP.md
related_docs:
  - docs/ideas/app-cli-ux-redesign.md
---

# CLI UX redesign D — deliberate snapshot update

**Status:** done
**Last checked:** 2026-07-16

## Goal

Implement the single-snapshot `update` command with validation-before-action,
a complete plan, explicit confirmation, independent automation controls, and
fail-closed workspace and adhoc execution.

## Context

Depends on tasks A–C and consumes only snapshot format 2. There is no batch
apply and no scan-plus-update command. Every mutation starts from one snapshot
created by a previous `scan` invocation.

The current repo-local wording says package managers run only in containers,
while existing `internal/localupdate` and the approved CLI contract define an
explicitly less-isolated adhoc local path. This task must reconcile the
documentation and implementation precisely: registered workspaces remain
container-only; host package managers are permitted only for an explicit
`--directory`-origin snapshot with `--execution local` and the restricted
copy-back contract. No broader host execution is authorized.

Legacy update and run forms remain until task E so automation can be migrated
after the new command is complete.

## Dependencies

- `15-07-26-app-cli-ux-redesign-a-parser.md`
- `15-07-26-app-cli-ux-redesign-b-project-config.md`
- `15-07-26-app-cli-ux-redesign-c-scan-snapshots.md`

## Stable State After Merge

- New `update SNAPSHOT_ID` is complete and documented.
- Existing scheduler units still run through the legacy path until task E.
- New and legacy paths coexist without weakening snapshot, sandbox, or policy
  checks.

## Implementation Steps

1. Implement `update [options] SNAPSHOT_ID` with exactly one positional ID and
   flags accepted before or after it.
2. Validate format, expiry, origin, target, input hashes, policy file type/hash,
   scan-time gates, and candidate admissibility before Docker/tool checks or
   any write.
3. Render a deterministic plan containing target, origin, files, version
   transitions, tests, possible commit/push, execution mode, and every
   effective security gate.
4. Require confirmation for workspace and adhoc update. In non-TTY or with
   `--no-input`, require `--yes`; make `--json`, `--no-input`, and `--yes`
   independent.
5. Implement workspace apply through the existing sandbox/pipeline: update,
   checks, configured tests, and configured commit/push only after approval.
6. Implement workspace `--dry-run` entirely in the disposable sandbox with no
   working-copy mutation, commit, or push.
7. Implement adhoc `--execution container` with the pinned update profile,
   fail-closed egress, and only approved package registries.
8. Implement explicit adhoc `--execution local` using only the resolved package
   manager and a private writable copy; never allow automatic fallback.
9. Restrict adhoc host writes to recognized manifest and lock files. Verify
   consistency and atomically copy back only those files; treat any other diff
   or host path as a security failure.
10. Keep adhoc tests disabled because no trusted `TestProfile` exists.
11. Implement apply-time `--allow-scripts` and
    `--allow-unverified-release-age`; never inherit them from scan and always
    show them in the plan.
12. Implement update JSON envelopes for success, cancellation, dry-run,
    validation failure, environment failure, test failure, and partial
    post-action state where relevant.
13. Preserve Ctrl-C ownership, bounded cleanup, atomicity, and clear final
    summaries for changed files, tests, commit, and push.
14. Update `app/AGENTS.md` and `app/PROJECT_MAP.md` so their local-execution
    rules describe the narrow explicit adhoc exception without weakening the
    workspace container-only invariant.

## Definition Of Done

- [ ] Update accepts exactly one format-2 snapshot and never recalculates or
  broadens its plan.
- [ ] All snapshot validation happens before environment checks and writes.
- [ ] Every real update requires confirmation or `--yes`, including workspace
  commit/push flows.
- [ ] `--json` never authorizes mutation; `--no-input` never implies yes.
- [ ] Workspace update remains container-only and runs configured tests.
- [ ] Adhoc local execution requires an explicit flag and cannot write outside
  recognized manifest/lock files.
- [ ] Adhoc update never runs project tests.
- [ ] Dry-run creates no durable working-copy, commit, push, or adhoc host-file
  changes.
- [ ] Security gates are fail-closed and covered one row per test case.
- [ ] Cancellation and failure preserve atomic host state and report what, if
  anything, completed.
- [ ] Repo-local architecture guidance matches the implemented narrow local
  mode exception.
- [ ] `docker compose run --rm test`, `race`, and `lint` pass.

## Out Of Scope

- Batch apply or `run` replacement inside the CLI.
- Scheduler/service migration.
- Removal of legacy commands.
- Adhoc project test discovery.

## Related

- Source contract: `docs/ideas/app-cli-ux-redesign.md`
- Previous task: `docs/backlog/todo/15-07-26-app-cli-ux-redesign-c-scan-snapshots.md`
- Next task: `docs/backlog/todo/15-07-26-app-cli-ux-redesign-e-migration.md`

[Short summary](../short/15-07-26-app-cli-ux-redesign-d-update.md)
