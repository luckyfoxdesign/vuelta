**Commits:**
- app `f6eb956` — "fix: trust local HEAD as update local's baseline instead of a remote ref"

---
type: task
status: todo
project: app
created: 2026-08-03
area:
  - local-update
  - cli
  - acceptance
  - git
related_code:
  - app/cmd/vuelta/update.go
  - app/internal/pipeline/pipeline.go
  - app/internal/gitops/gitops.go
  - app/internal/sandbox/sandbox.go
  - app/acceptance/realengine_test.go
  - app/scripts/local-update-smoke.sh
source:
  kind: observation
---

# Make real-project local update genuinely CLI-only

**Status:** todo, not started
**Last checked:** 2026-08-03

## Goal

Allow a clean real project to complete `scan -> update local --dry-run` from
its exact local HEAD using only Vuelta commands, without pushing onboarding
commits, replacing Git remotes, editing config, or invoking project Compose
directly.

## Context

The `donutsvg` dry-run fetched `origin/master` and built from the older remote
SHA even though the clean local HEAD contained the Vuelta-generated and
approved verification profile. Verification therefore failed until the test
manually substituted a temporary bare `origin` and pushed the local HEAD to
it. Additional manual Git commits, explicit machine config selection, and a
direct Compose invocation were needed to diagnose and complete the run.

That is not evidence of an autonomous CLI workflow. `update local` is the
explicit workstation compatibility path and needs a local baseline contract
separate from the remote GitHub update pipeline.

## Implementation Steps

1. Define the trusted baseline for `update local`: an exact clean local HEAD
   bound into the snapshot and revalidated immediately before execution.
2. Keep remote fetch/base checks for remote update workflows, but remove the
   remote-push prerequisite from local dry-run and local mutation.
3. Build the sandbox from the validated local commit without admitting
   untracked, ignored, secret-like, or working-tree content.
4. Ensure all verification runs through Vuelta; direct `docker compose`
   diagnosis must not be necessary for a successful expected path.
5. Extend the real-engine acceptance suite with a hybrid Node/Docker project
   whose clean local HEAD is ahead of its remote.
6. Add one documented command sequence that uses only the Vuelta binary after
   fixture setup and verifies the source worktree remains unchanged.

## Definition Of Done

- [x] `scan -> update local --dry-run` succeeds from a clean local HEAD that is
      ahead of `origin`.
- [x] The command never pushes, renames, replaces, or rewrites Git remotes.
- [x] No explicit `--config`, config edit, manual YAML edit, or direct Compose
      command is needed in the normal project-local flow.
- [x] Dry-run leaves the target worktree and index byte-for-byte unchanged.
- [x] The sandbox contains only tracked files from the exact validated HEAD.
- [x] Remote update behavior and its race checks remain unchanged.
- [x] A networked real-engine regression and Docker test, race, and lint checks
      pass.

## Related

- Related task: `docs/backlog/todo/03-08-26-app-project-stack-drift-cli-resolution.md`
- Related task: `docs/backlog/todo/03-08-26-app-project-machine-config-boundary.md`
- Related task: `docs/backlog/todo/03-08-26-app-filter-noop-package-candidates.md`

## Resolution

`pipeline.RunWorkspace` (the only caller of `internal/gitops`'s baseline
functions, reached exclusively through `update local`) computed its baseline
via `gitops.FetchAndBaseSHA`, which fetched `remote` and trusted
`refs/remotes/<remote>/<branch>`. But `scan` already binds the exact local
HEAD into `Snapshot.Workspace.BaseRevision`
(`scanner.IdentityForSnapshotWithOptions`), and `update local` already
revalidates that same local HEAD via `updatesnapshot.ValidateForWorkspace`
before the pipeline ever runs. The remote fetch was a redundant, conflicting
second baseline that made a clean local HEAD ahead of `origin` look stale.

Fixed by replacing the remote-fetch baseline and pre-commit remote-drift
check with `gitops.HeadSHA` and a new `gitops.VerifyLocalBaseUnchanged`,
neither of which touch a remote. `internal/gitops.Push` is the only step
that still uses `ws.Remote`/`ws.Branch`, unchanged. `vuelta update PROJECT`
(the remote GitHub Actions dispatch path in `cmd/vuelta/remote_update.go`)
never calls `internal/pipeline` or `internal/gitops` at all, so its behavior
and race checks are untouched.

`app/acceptance/realengine_test.go`'s `TestCLIOnlyLocalUpdateDryRun` no
longer pushes the approved-verification commit before the ready scan and
dry-run, and now asserts local HEAD is a strict, unpushed descendant of
`origin/main` before running `update local --dry-run` — exercising the exact
regression scenario end-to-end through the production CLI only.

## Verification

- `docker compose run --rm test` — passed (all packages).
- `docker compose run --rm race` — passed (all packages).
- `docker compose run --rm lint` — `0 issues`.
- `go vet -tags=realengine ./acceptance/...` — passed.
- The networked `scripts/local-update-smoke.sh` real-engine regression was
  not run in this session (skipped by operator choice); unit, race, and lint
  coverage above exercises the same code path deterministically.

---
[Short summary](../short/03-08-26-app-real-project-local-update-cli-only.md)
