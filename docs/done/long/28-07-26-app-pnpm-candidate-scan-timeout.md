---
type: done_long
status: done
project: app
created: 2026-07-28
area:
  - scanning
  - node
  - reliability
  - containers
related_code:
  - app/internal/ecosystem/candidate_errors.go
  - app/internal/ecosystems/adapters.go
  - app/internal/updater/snapshot.go
  - app/internal/updater/updater.go
  - app/internal/dockerexec
  - app/internal/scancontainer
  - app/cmd/vuelta/scan.go
  - app/cmd/vuelta/scan_test.go
  - app/acceptance/corpus.example.yaml
related_docs:
  - docs/done/long/28-07-26-app-scan-timeout-leaves-docker-egress-orphans.md
  - docs/backlog/todo/28-07-26-app-adaptive-scanner-memory-budget.md
source:
  kind: observation
---

**Commits:**
- app `13afa99` — "fix: bound pnpm candidate scanning"

# Bound And Diagnose The Gperdomor Pnpm Candidate Scan

**Status:** done
**Last checked:** 2026-07-28

## Goal

Prevent a pnpm candidate command from consuming the entire outer scan timeout,
and return a stage-specific, actionable result while preserving completed scan
stages.

## Context

The pinned `gperdomor-oss-pnpm-workspace` case timed out after five minutes in
both passes of corpus run `20260728-131617`. Its bounded log reached:

```text
Scanning pnpm packages for updates...
```

and never produced a Vuelta JSON envelope because the corpus harness terminated
the whole process. Vulnerability scanning had already completed. The external
cleanup guardian correctly reclaimed owned resources, so this task is about
the candidate command's runtime and diagnostic contract, not orphan cleanup.

Merely increasing the harness timeout would make a deterministic hang more
expensive and would still omit the failed stage from the report.

## Implementation Steps

1. Reproduce the pinned case and determine whether pnpm is blocked on workspace
   traversal, registry requests, proxy behavior, output collection or process
   cleanup.
2. Fix the underlying boundedness issue where possible without running project
   lifecycle scripts or relaxing mandatory egress controls.
3. Add an owned, cancellation-aware deadline around candidate-scanner
   execution so it expires before the outer corpus/process deadline.
4. Propagate cancellation through Docker attach/wait and cleanup paths; every
   spawned process or container must have a bounded lifetime.
5. Return a stable structured failure such as `package_scan_timeout` on the
   `candidate` stage, preserve completed vulnerability results, and include a
   bounded sanitized diagnostic naming the manager and effective deadline.
6. Add unit/integration coverage for a blocked scanner, cancellation, cleanup,
   and a subsequent successful scan.
7. Run `gperdomor-oss-pnpm-workspace` twice and confirm either a successful
   candidate scan or a deterministic structured partial before the outer
   harness deadline.

## Definition Of Done

- [x] The case no longer ends as an envelope-less outer five-minute timeout.
- [x] Candidate timeout is stage-specific, structured and actionable.
- [x] Completed vulnerability results survive candidate timeout.
- [x] Cancellation stops the pnpm scanner and reclaims only Vuelta-owned
      resources.
- [x] No project lifecycle scripts run and egress policy is unchanged.
- [x] Both repeated corpus passes produce the same bounded classification.

## Findings

The pinned scanner was not blocked on Docker attach, workspace traversal, the
egress proxy, or the release-age option. Under the production 1 GiB container
limit, `pnpm outdated` held one CPU continuously and stayed near 820 MiB for
more than 6 minutes because Node was under severe garbage-collection pressure.
Disabling `minimumReleaseAge` reproduced the same behavior.

With the same pinned input, image, network, command, and one-CPU limit, raising
only the bounded memory limit to 2 GiB produced valid JSON and the expected
pnpm exit code 1 in about 30 seconds without an OOM.

## Implementation

- The pnpm adapter declares a 2 GiB scanner memory limit; other candidate
  scanners retain the 1 GiB default.
- Candidate execution has an owned two-minute deadline. Expiry cancels Docker
  attach/wait, runs the existing independent bounded cleanup, and returns
  `package_scan_timeout` with the manager and effective deadline.
- Candidate timeout keeps completed vulnerability stages and produces a
  partial result instead of losing the JSON envelope.
- Regression coverage exercises a blocked candidate scanner, timeout
  classification, partial-result preservation, exact owned-resource cleanup,
  and a subsequent successful scan.

## Verification

- `docker compose run --rm test`
- `docker compose run --rm race go test -race ./cmd/vuelta ./internal/scancontainer ./internal/updater`
- `docker compose run --rm lint`
- Corpus run `20260728-205544`: both
  `gperdomor-oss-pnpm-workspace` passes completed in 32.086 s and 29.971 s.
  Both returned the same bounded `package_output_schema_mismatch` partial
  result rather than an envelope-less timeout. Strict pnpm output-schema
  expansion remains separate work and was not weakened here.

## Related

- Cleanup guardian:
  `docs/done/long/28-07-26-app-scan-timeout-leaves-docker-egress-orphans.md`
- Adaptive scanner budget:
  `docs/backlog/todo/28-07-26-app-adaptive-scanner-memory-budget.md`
- Reproduce:
  `scripts/corpus-scan.sh /absolute/path/to/vuelta-corpus --case gperdomor-oss-pnpm-workspace`

---
[Short summary](../short/28-07-26-app-pnpm-candidate-scan-timeout.md)
