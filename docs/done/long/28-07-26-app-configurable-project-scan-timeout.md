---
type: done_long
status: done
project: app
created: 2026-07-28
area:
  - scanning
  - cli
  - reliability
  - containers
related_code:
  - app/cmd/vuelta/scan.go
  - app/cmd/vuelta/scan_test.go
  - app/cmd/vuelta/cli.go
  - app/cmd/vuelta/cli_test.go
  - app/internal/dockerexec
  - app/internal/scancontainer
  - app/internal/runlease
  - app/internal/egress
  - app/internal/corpus/report.go
  - app/internal/corpus/report_test.go
  - app/internal/updatesnapshot/snapshot.go
  - app/internal/updatesnapshot/snapshot_test.go
  - app/README.md
source:
  kind: discussion
---

**Commits:**
- app `849513d` — "feat: add configurable project scan timeout"

# Add A Configurable Project Scan Timeout

**Status:** done
**Last checked:** 2026-07-29

## Goal

Bound each production project scan with an operator-visible deadline while
preserving completed stage results, deterministic cleanup and continuation
across `vuelta scan --all`.

## Context

`vuelta scan` previously propagated cancellation into its stages but did not
give an operator a top-level per-project timeout. A blocked scanner could
therefore keep a normal project scan running until an external caller, such as
the acceptance corpus harness, terminated the process.

The project timeout is a production backstop. It is separate from the corpus
case timeout and does not replace shorter stage-specific deadlines around
package, vulnerability, image or registry operations.

## Interface

```text
vuelta scan --directory . --timeout 10m
vuelta scan --project api --timeout 10m
vuelta scan --all --timeout 10m
```

- Default: `4m` per project.
- Maximum override: `1h`.
- For `--all`, every selected project receives a fresh independent deadline.
- The timeout bounds one project's scan pipeline. Final CLI rendering and
  independently bounded owned-resource cleanup are not charged to it.

The default keeps the production deadline below the corpus harness's
five-minute default. Existing stage-specific deadlines remain active; a
smaller explicit project timeout becomes the earlier backstop.

## Implementation Steps

1. Add `--timeout DURATION` to scan parsing, help and examples. Parse it
   strictly, reject missing, malformed, zero, negative, duplicate and
   above-maximum values before configuration loading or Docker preflight.
2. Create a fresh child context for every selected target immediately before
   `scanOneTarget`; do not place one shared deadline around `--all`.
3. Propagate the target context through every requested stage, Docker
   attach/wait path and owned-resource cleanup boundary without replacing
   shorter stage-specific deadlines.
4. Track the active stage so deadline expiry produces a stable structured
   `scan_timeout` result that names the stage and effective duration, preserves
   completed stages and marks unstarted stages explicitly.
5. Do not publish a new ready update snapshot for a timed-out project. Preserve
   existing snapshots and write the bounded project scan report when safe.
6. Continue with later targets after a timeout under `--all`; user cancellation
   or termination signals must still stop the full invocation.
7. Record the effective timeout in JSON and human output, and add unit and
   integration coverage for defaulting, overrides, validation, stage
   preservation, cleanup and multi-project continuation.
8. Document the deadline hierarchy: stage timeout < project timeout < external
   harness or scheduler timeout.

## Definition Of Done

- [x] `vuelta scan --directory . --timeout 10m` bounds that project scan.
- [x] Omitting `--timeout` applies the documented four-minute default.
- [x] Invalid and excessive values fail before configuration or Docker work.
- [x] `--all` applies the deadline independently and continues after a timed-out
      project.
- [x] JSON and human output identify `scan_timeout`, the active stage and the
      effective duration without discarding completed stage results.
- [x] A timed-out scan creates no ready update snapshot and preserves existing
      project state.
- [x] Cancellation stops owned child processes and containers; unrelated
      Docker resources are never targeted.
- [x] Help, README examples and tests cover the new behavior.

## Implementation

- Added strict `--timeout DURATION` parsing with a four-minute default and
  one-hour maximum.
- Applied a fresh child deadline to every selected project while preserving
  parent signal cancellation for the full invocation.
- Added stable `scan_timeout` JSON and human results with the active stage,
  effective duration, completed stages and explicit `not_started` stages.
- Prevented timed-out scans from publishing ready snapshots. A deadline racing
  with snapshot persistence retracts only the newly created snapshot.
- Kept report rendering and existing bounded Vuelta-owned cleanup outside the
  project deadline.
- Classified structured production scan timeouts as timeouts in corpus reports.
- Updated CLI help, examples and the README deadline hierarchy.

## Verification

- `docker compose run --rm test`
- `docker compose run --rm race`
- `docker compose run --rm lint`
- focused CLI, snapshot and corpus tests after the final snapshot race fix
- `git diff --check`

The full test, race and lint suites passed. No live networked production scan
was performed.

## Related

- Stage-specific pnpm candidate deadline:
  `docs/done/long/28-07-26-app-pnpm-candidate-scan-timeout.md`
- Corpus acceptance deadline:
  `docs/done/long/28-07-26-app-corpus-configurable-case-timeout.md`

---
[Short summary](../short/28-07-26-app-configurable-project-scan-timeout.md)
