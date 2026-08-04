**Commits:**
- app `17d3255` — "fix: resolve hybrid project scan and update drift"

---
type: task
status: wip
project: app
created: 2026-08-04
area:
  - cli
  - project-config
  - stack-detection
  - regression-review
related_code:
  - app/cmd/vuelta/scan_config.go
  - app/cmd/vuelta/scan_config_test.go
  - app/cmd/vuelta/update.go
  - app/cmd/vuelta/update_test.go
  - app/internal/config/project.go
  - app/internal/configinit
  - app/internal/updater/snapshot.go
related_docs:
  - docs/done/long/03-08-26-app-project-stack-drift-cli-resolution.md
  - docs/done/short/03-08-26-app-project-stack-drift-cli-resolution.md
  - docs/backlog/todo/04-08-26-app-verify-profile-05-clean-sandbox-dependencies.md
source:
  kind: discussion
---

# Review project stack drift CLI resolution after the 17928c2 fix

**Status:** wip
**Last checked:** 2026-08-04

## Goal

Review the current stack-drift implementation against the behavior promised by
commit `17928c2` and restore a fully CLI-only scan/update workflow for hybrid
Node/Docker projects.

## Reproduction

The real `dev/donutsvg` project contains Node signals and a Vuelta-generated
`compose.verify.yml`, so fresh detection reports `docker,node`.

1. Remove the project-local `.vuelta.yaml` and run `vuelta scan --directory
   PATH --stack node --no-input --json`; onboarding succeeds and persists
   `workspace.stack: node`.
2. Approve the existing verification profile with
   `vuelta project verify approve --directory PATH --yes`.
3. Run `vuelta scan --directory PATH --no-input --json` again.

The originally reported third-command failure is fixed in the checked-out
`17928c2` implementation: persisted `node` remains valid when detection returns
`docker,node`.

The real CLI review exposed the downstream blocker on case-insensitive macOS
filesystems. A single tracked `Dockerfile` is detected as both `Dockerfile` and
`dockerfile`; a repeated base image in a multi-stage file then produces four
identical candidates. Snapshot identity fails closed because the synthetic
lowercase path is not tracked:

```text
allowlisted scan input dockerfile must be tracked
```

This was reproduced with a freshly built `48f5f9d` CLI against the clean
`dev/donotremindme/landing` repository after CLI-only verification generation
and approval. Stack detection itself correctly returned `docker,node`.

The corrected discovery reduced the result to two candidates, but the old
project policy still contained both spellings. Project-policy loading now
normalizes that specific historical alias in memory to the single exact
on-disk spelling without rewriting versioned YAML; genuinely distinct files
on a case-sensitive filesystem remain distinct. The resulting full scan
created snapshot `rEg62NeQKj4mgQnwujjeNA` with one `Dockerfile` candidate.

The first real update attempt then exposed an independent Docker-only CLI
resolution bug: `executeWorkspaceUpdate` unconditionally resolved a package
toolchain even when `workspace.package_manager` was empty, failing with
`unsupported ecosystem: docker/`. Docker-only execution now skips package
toolchain resolution while package workspaces retain the snapshot-bound path.
The update subsequently reached the configured verification gate and failed
closed there without durable changes; the generated `npm run build` Compose
profile cannot build a clean tracked-files-only Docker workspace without
installed dependencies. That project-profile limitation is separate from
stack/toolchain resolution, remains visible rather than bypassed, and is
tracked by
`docs/backlog/todo/04-08-26-app-verify-profile-05-clean-sandbox-dependencies.md`.

Review conclusion: `17928c2` is present and implements the promised
persisted-stack behavior. The original failure was incorrectly attributed to
stack drift; the real regressions were downstream Dockerfile case aliasing,
duplicate image candidates, and Docker-only update toolchain resolution. The
corrective implementation is app commit `17d3255`.

## Review Questions

1. Is the checked-out implementation actually the one described by
   `03-08-26-app-project-stack-drift-cli-resolution` and commit `17928c2`?
2. Does drift detection treat a persisted stack as valid when it remains a
   member of the freshly detected signal set?
3. Does an explicit `--stack` repair only genuine drift through an atomic CLI
   write, without requiring manual YAML deletion or editing?
4. Does approving a verification profile or generating `compose.verify.yml`
   avoid invalidating the project's persisted stack on the next scan?

## Definition Of Done

- [x] The reproduction above passes for `dev/donutsvg` (or an equivalent
      hybrid Node/Docker fixture) without manual `.vuelta.yaml` edits.
- [x] A persisted `node` selection remains valid when detection returns
      `docker,node`.
- [x] Root Docker inputs preserve their actual on-disk spelling and do not
      create case aliases on case-insensitive filesystems.
- [x] Repeated identical image references in one Dockerfile produce one update
      candidate per file/reference/digest tuple.
- [x] Genuine stack changes have a documented, non-interactive CLI repair.
- [x] Regression tests cover onboarding, verification approval, repeated scan,
      and update-snapshot creation for a hybrid project.
- [x] Docker tests, race tests, lint, and relevant CLI acceptance checks pass.
- [x] The task records whether `17928c2` was missing, regressed, or incorrectly
      exercised, with the short commit hash of any corrective fix.

## Related

- Prior implementation task: `docs/done/long/03-08-26-app-project-stack-drift-cli-resolution.md`
- Prior summary: `docs/done/short/03-08-26-app-project-stack-drift-cli-resolution.md`
- Follow-up: `docs/backlog/todo/04-08-26-app-verify-profile-05-clean-sandbox-dependencies.md`

[Short summary](../short/04-08-26-app-review-project-stack-drift-cli-resolution.md)
