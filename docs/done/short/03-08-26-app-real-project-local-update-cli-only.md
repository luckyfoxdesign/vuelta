# Make Real-Project Local Update Genuinely CLI-Only

**Commits:**
- app `f6eb956` — "fix: trust local HEAD as update local's baseline instead of a remote ref"

## What Changed

- Replaced `update local`'s remote-fetch baseline (`gitops.FetchAndBaseSHA`,
  which required the local HEAD to already be pushed to `origin`) with the
  exact clean local HEAD already bound into the snapshot at `scan` time and
  already revalidated by `updatesnapshot.ValidateForWorkspace`.
- Added `gitops.VerifyLocalBaseUnchanged` as the local-only, remote-free
  pre-commit race check, replacing `gitops.VerifyBaseSHAUnchanged`.
- Left `vuelta update PROJECT` (the GitHub Actions dispatch path) and
  `gitops.Push`'s remote/branch handling completely untouched — neither
  ever depended on the removed functions.
- Updated `TestCLIOnlyLocalUpdateDryRun` to stop pushing the approved
  verification commit before dry-run, and to assert local HEAD is an
  unpushed descendant of `origin/main`, so the acceptance suite now
  exercises a clean local HEAD ahead of origin end-to-end through the
  production CLI only.
- Added unit regression coverage in `internal/gitops` and `internal/pipeline`
  for the ahead-of-origin dry-run and mutation scenarios, and documented the
  new local-baseline contract in `app/PROJECT_MAP.md`.
- Docker test, race, and lint all passed.

[Full plan](../long/03-08-26-app-real-project-local-update-cli-only.md)
