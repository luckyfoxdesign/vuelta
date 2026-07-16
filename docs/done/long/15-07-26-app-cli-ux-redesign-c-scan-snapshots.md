**Commits:**
- app `5bd13ee` — "feat: unify scan snapshots"

---
type: task
status: done
project: app
created: 2026-07-15
area:
  - cli
  - scanning
  - snapshots
  - security
related_code:
  - app/cmd/vuelta/main.go
  - app/cmd/vuelta/main_test.go
  - app/internal/config/config.go
  - app/internal/scanner
  - app/internal/updater
  - app/internal/vulnscan
  - app/internal/localupdate
  - app/internal/updatesnapshot
  - app/internal/egress
related_docs:
  - docs/ideas/app-cli-ux-redesign.md
---

# CLI UX redesign C — unified scan and snapshot format 2

**Status:** done
**Last checked:** 2026-07-16

## Goal

Replace the overlapping scan entrypoints with one explicit, read-only `scan`
command and introduce snapshot format 2 for both registered workspaces and
adhoc directories.

## Context

Depends on tasks A and B. The new scan contract has four explicit target
modes: current registered project, `--project`, `--directory`, and `--all`.
No target may implicitly mean all projects, and scanning an unregistered
directory must never add it to config.

Snapshot format 2 adds security-relevant required fields: origin, adhoc
identity, policy path/hash, scan-time gates, and release-age verification
markers. Short-lived format-1 snapshots are intentionally invalidated rather
than migrated.

Legacy scan/update commands remain callable until task E. During this
intermediate merge, any legacy producer or consumer that uses
`updatesnapshot` must be made format-2-compatible so the repository remains
operational.

## Dependencies

- `15-07-26-app-cli-ux-redesign-a-parser.md`
- `15-07-26-app-cli-ux-redesign-b-project-config.md`

## Stable State After Merge

- New `scan` is the documented primary read-only entrypoint.
- Legacy `package ...` and `run` forms still work where retained for migration.
- Every newly created snapshot is format 2.
- Format-1 snapshots fail closed with an actionable `exitSnapshot` error.
- No new `update` apply behavior yet.

## Implementation Steps

1. Implement target resolution for current registered project,
   `-p`/`--project`, `-d`/`--directory`, and explicit `--all`; reject conflicting
   selectors and ambiguous nested paths.
2. Make no-target scan resolve the registered workspace containing cwd and
   provide actionable `--directory .`, `project add .`, and `--all` hints when
   none exists.
3. Unify vulnerability and package candidate scanning behind
   `--only vulnerabilities|packages`; remove the contradictory dual-skip model
   from the new command.
4. Add explicit `--execution container|local`: registered workspaces are
   container-only; local execution is allowed only for explicit adhoc paths;
   automatic fallback and routing prompts are forbidden.
5. Preserve fail-closed CVE behavior: requested vulnerability scans fail when
   no scanner is available, while every skipped tool is represented explicitly.
6. Make `--policy` optional for adhoc scans while retaining the default
   release-age gate and explicit `--min-release-age 0` weakening.
7. Record per-candidate release-age verification and scan-time
   `--allow-project-config`/`--min-release-age` values in the policy identity.
8. Bump `updatesnapshot.FormatVersion` from 1 to 2 and add origin, canonical
   adhoc path, input hashes, policy path/sentinel/hash, scan-time gates, and
   unverified markers.
9. Reject format 1 with `exitSnapshot` and the hint to rerun `vuelta scan`;
   add an explicit compatibility test.
10. Emit one snapshot only for each successful target with package candidates.
    For `--all`, continue after per-project failures and preserve successful
    snapshots.
11. Implement the common JSON envelope, structured errors, warnings,
    `status: ready|clean|failed`, summaries, and stable `snapshot_id` fields.
12. Add `--fail-on vulnerabilities` with exit code 5. Define priority exactly:
    preflight config/environment errors keep 2/4; any failed result after batch
    processing begins returns 1; findings return 5 only when there are no failed
    results; otherwise return 0.
13. End human output with a copyable `vuelta update [--config PATH] ID` for
    every ready snapshot.

## Definition Of Done

- [ ] No-target scan never selects all projects implicitly.
- [ ] `--project`, `--directory`, and `--all` are mutually exclusive and have
  deterministic canonical-path behavior.
- [ ] Scan is read-only in every execution mode.
- [ ] Registered workspace package managers remain container-only.
- [ ] Explicit adhoc local scan is auditable and has no automatic fallback.
- [ ] Format 2 contains every required identity and security field.
- [ ] Format 1 is rejected with code 3 and a rerun-scan hint.
- [ ] Partial `--all` results preserve successful snapshots and return code 1.
- [ ] Partial failure takes precedence over `--fail-on` code 5 without losing
  findings from JSON.
- [ ] JSON is valid on success, clean results, findings, partial failure, and
  top-level failure.
- [ ] Legacy snapshot consumers/producers still needed before task E work with
  format 2.
- [ ] Tests cover target resolution, all `--only` modes, execution modes,
  policy identity, release-age verification, JSON, and exit-code precedence.
- [ ] `docker compose run --rm test`, `race`, and `lint` pass.

## Out Of Scope

- Applying a snapshot through the new `update` contract.
- Batch apply.
- Project tests for adhoc directories.
- Removal of legacy commands or scheduler migration.

## Related

- Source contract: `docs/ideas/app-cli-ux-redesign.md`
- Previous task: `docs/backlog/todo/15-07-26-app-cli-ux-redesign-b-project-config.md`
- Next task: `docs/backlog/todo/15-07-26-app-cli-ux-redesign-d-update.md`

[Short summary](../short/15-07-26-app-cli-ux-redesign-c-scan-snapshots.md)
