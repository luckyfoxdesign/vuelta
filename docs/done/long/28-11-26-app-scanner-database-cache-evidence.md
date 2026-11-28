---
type: done_long
status: done
project: app
created: 2026-11-28
area:
  - scanners
  - observability
related_code:
  - app/internal/vulnscan/database.go
  - app/internal/vulnscan/vulnscan.go
  - app/cmd/vuelta/scan.go
  - app/cmd/vuelta/scan_image.go
  - app/internal/vulnscan/built_image.go
  - app/.github/workflows/vulnerability-scan.yml
related_docs:
  - docs/product/architecture/image-scan-live-acceptance.md
source:
  kind: observation
---

# Report native Trivy database cache reuse and acquisition

**Commits:**
- app `54132fa` — "feat: expose native Trivy database cache observations"
- app `eeb74d3` — "test: retain bounded database cache acceptance evidence"
- app `36ef129` — "test: preserve bounded cache evidence when acceptance fails"

**Status:** done — completed on 2026-11-28
**Last checked:** 2026-11-28

## Goal

Expose bounded database-cache evidence in successful read-only scan JSON so
an external maintenance worker can distinguish native reuse from a database
download without inspecting Docker storage or inferring network savings from time.

## Context

The accepted CLI at app commit `39569c4` already shares Trivy database volumes
by scanner image, validates age and integrity, coordinates callers, and keeps
two generations. These mechanisms must be reused unchanged. `Report` in
`internal/vulnscan/vulnscan.go` and `scanResult` in `cmd/vuelta/scan.go` do not
expose successful database acquisition metadata. `scanCapability` exposes cache
status/age on acquisition failures only.

A maintenance-worker acceptance with two real projects and a repeated workflow
proved one approved scanner identity and image restore with zero build/pull.
It cannot prove DB download counts or report DB UpdatedAt from current JSON.
That worker's frozen contract requires an upstream task rather than a custom
database implementation or a bypass around Vuelta's Docker boundary.

Assumption: this is additive observability in the existing JSON schema, not a
new database-management command. Project identities, reports and findings stay
separate. The worker may adopt a newly accepted binary only in its own follow-up.

## Non-goals

- Do not change database selection, age policy, locking, generations, retries,
  registry allowlists, integrity checks, or the existing acquisition boundary.
- Do not add DB import/export, a shared server, background collectors, or direct
  worker access to Vuelta's volumes or Docker configuration.
- Do not change scanner versions, dependencies, findings, exit codes, or fix policy.
- Do not publish a binary, change a maintenance-worker pin, activate routines,
  deploy, or access production as part of this task.

## Invariants

- Add an optional `database_caches` array to applicable scan result JSON, covering
  both package and explicit-image scan paths. Records contain scanner image,
  opaque image-derived cache identity, `cache_status`, actual `updated_at` when
  known, and numeric `download_attempts` attributed to the reported invocation.
- Native observed statuses distinguish `hit`, `miss`, `refreshed`, and `failed`.
  A cache hit has zero download attempts; count an attempt only when the native
  download-db-only command is actually invoked. Retried acquisition counts each
  attempt. Reused records are bounded by unique scanner/cache identities.
- Read the timestamp from validated native metadata. Unknown observations stay
  absent and must not be presented as zero downloads or a fresh DB. Never use
  wall-clock now or project duration as an observed database timestamp.
- A failed download, stale or invalid cache remains failed/partial with existing
  capabilities and exit behavior. Telemetry cannot turn unavailable coverage clean.
- Success and failure records never include credentials, raw subprocess output,
  daemon/socket paths, host paths, repository contents, or registry auth settings.
- Repeated separate scans with the same valid native cache report the same DB
  identity/timestamp and zero additional acquisition attempts on the second scan.
- Existing JSON consumers may ignore the additive field; unrelated output and
  human-readable errors remain compatible. No package manager runs on the host.

## Change Budget

- At most 5 production files: app/internal/vulnscan/database.go,
  app/internal/vulnscan/vulnscan.go, app/cmd/vuelta/scan.go,
  app/internal/vulnscan/built_image.go, and
  app/.github/workflows/vulnerability-scan.yml. Tests and docs are outside the limit.
- 0 new dependencies, 0 services, 0 new abstraction layers or command families.
- At most one bounded record per scanner/cache identity in each result.
- Stop and revise the contract if propagation requires a sixth production file,
  a JSON schema break, a new platform/runtime requirement, Docker authority beyond
  the native boundary, reading secrets, or changing database lifecycle semantics.

## Verification

Run from the Vuelta workspace root. This repository has no scripts/verify.sh;
use its configured Docker gates directly, with no env-file interpolation:

```bash
docker compose --project-directory app --env-file /dev/null run --rm lint
docker compose --project-directory app --env-file /dev/null run --rm test
docker compose --project-directory app --env-file /dev/null run --rm race go test -race ./internal/vulnscan ./cmd/vuelta
docker compose --project-directory app --env-file /dev/null run --rm build
```

Extend the native database lifecycle tests for cold acquisition, valid reuse by
separate scanner instances, stale refresh, retry counts, rejected integrity,
cancellation and unavailable metadata; assert the reported observations as well
as existing behavior. Test CLI serialization on success and failure for package
and explicit-image paths, including unchanged exit codes and unknown metadata.
Keep existing native lifecycle tests; do not replace them with worker stubs.

For live acceptance, use a non-production Linux runner and the existing accepted
read-only scan procedure on two distinct allowed inputs, sequentially with one
approved config/daemon. Save exact commands, binary/image identities and separate
reports privately. An initially empty native cache must show a successful cold
acquisition, its actual timestamp and attempt count; the second invocation must
show a hit with the same identity/timestamp and zero download attempts. Do not
remove existing volumes or rewrite metadata to manufacture the cold case.

## Implementation Steps

1. Trace native acquisition to both CLI JSON paths and freeze the additive record.
2. Carry observations from the existing native lifecycle without changing decisions.
3. Serialize bounded, sanitized records and extend lifecycle/CLI regression tests.
4. Run Docker gates and record the two-input live cold/hit acceptance.
5. Hand off the exact accepted source/binary identity to the worker task; do not publish it here.

## Execution Evidence — 2026-11-28

- User approved the implementation plan in the maintenance-worker conversation.
  Source starts at `39569c4`; isolated worktree `/tmp/vuelta-db-telemetry.By8iS8`,
  branch `task/scanner-database-cache-evidence`; unrelated `chart.svg` in the
  original code checkout and existing workspace changes are preserved.
- New code fact, before implementation: explicit-image JSON is owned by
  `internal/vulnscan/built_image.go` (`BuiltImageReport`) and already serialized
  directly by `cmd/vuelta/scan_image.go`. The four-file budget swaps the latter
  path for the report owner; no numeric budget increase or lifecycle change.

### External evidence and CI artifact amendment — 2026-11-28

- Implementation commit `54132faf1cdcc9694480ba82917a496d59a04b73`, Linux run
  `46164841035` — success, including native read-only scans, repair and real-engine
  acceptance. Local lint/test/race/build also passed, plus acceptance ShellCheck.
- Current managed environment blocks network without escalation and limits writes
  to the maintenance-worker workspace and temporary directories. GitHub status
  reads were approved; automatic approval review rejected fetching the full CI job
  log because it may contain secrets. No job log was downloaded or read.
- Before editing the workflow, the budget is amended to 5 production paths to
  retain only bounded DB observations as a dedicated JSON artifact. Reuse the
  already-pinned upload-artifact action, with seven-day retention. No broad log
  artifact, raw scanner output, credentials, project inputs or host paths.
- Read-only smoke retains its warm-run compatibility. A fresh Linux run must
  independently show real cold acquisition then native reuse in that artifact;
  job status or duration alone is not DB telemetry evidence.

### Final verification and handoff — 2026-11-28

- Source `36ef129fbffadaa3770a7bad564eba3aa49ac9c9`, tree
  `2dd2860b435eb487d97d5ffcda7dbe7b0b4024b1`; commits `54132fa`, `eeb74d3`,
  `36ef129` are pushed only to `task/scanner-database-cache-evidence`.
  Published base `feat/image-scan-live-acceptance` remains at `39569c4`.
- Configured local lint/test/race/build passed (exit 0). Executed in the isolated
  worktree with `-f compose.yml -f /tmp/vuelta-db-compose-override.yml` and
  `--env-file /dev/null`; the temporary override supplies `10.254.253.0/28`
  after Docker's default pool exhaustion. Runtime Go source is unchanged since
  `54132fa`; later commits affect only acceptance and workflow. The original
  checkout, its unrelated chart and workspace changes are preserved.
- Final exact-source Linux CI [46178014473](https://github.com/luckyfoxdesign/vuelta-cli/actions/runs/46178014473)
  passed all applicable steps: tests/build, read-only tracked fixtures, bounded
  artifact upload, repair, and real package/image repair acceptance.
  Previous `46177576350` failed in read-only smoke before an artifact existed;
  no unsupported root cause is asserted. The final run is green.
- Artifact `15276227532`, `trivy-database-cache-evidence` (551 B archive), contains
  only the allowlisted JSON. First input: `miss`, download_attempts 1; second
  input: `hit`, download_attempts 0. Both use scanner image
  `aquasec/trivy@sha256:cffe3f5161a47a6823fbd23d985795b3ed72a4c806da4c4df16266c02accdd6f`,
  cache key `2bc65f44cf124f34`, UpdatedAt `2026-11-28T13:03:49.996234356Z`.
  Metadata comes from native validated DB state on a fresh non-production runner.
  Attempts count native acquisition-command dispatches, not HTTP requests/bytes.
- Native/CLI regressions cover cold/hit, per-call scope, stale refresh, retries,
  invalid integrity, cancellation, package/built-image failure JSON and absent
  observations. ShellCheck passed. The controlled Docker exporter harness also
  passed success/failure, null error metadata and unknown-field/path exclusion;
  it is exporter coverage, not a substitute for the live DB evidence above.
- Binary artifact `15276960309` was checked as Linux/amd64 ELF and against its
  SHA256 file: `90eac47fc172d1890cd29734594320d478018bfd4ae0a9ebb4ad6d360638a2e7`
  (12,641,914 B). No release or worker binary pin changed.
- One evidence-only review of the final tree: decide intervention first — none
  warranted; `NO_BLOCKING_FINDINGS`, zero admitted blocker/high. Five production
  files match the amended contract, three test files; no dependency/service or
  Docker authority changes. Do not repeat this pass at completion without new
  external evidence. Detailed review is in the private handoff.
- Durable evidence is under
  `$HOME/.local/share/vuelta/acceptance/2026-11-28/database-cache/`: bounded DB
  JSON, binary/checksum, binary identity, review and handoff JSON with exact
  commands. Automatic approval also rejected copying raw local gate logs;
  the safer handoff omits all raw local/CI logs and stores exit-code metadata.
- Worker adoption and its two-real-project acceptance remain separate follow-up
  work. All task criteria below are evidenced, but WIP stays until explicit
  `/complete-task`; no done records, task deletion or default-branch merge here.

## Completion Evidence — 2026-11-28

- User explicitly requested `/complete-task` after implementation acceptance.
- Re-ran all four Verification gates on the exact source: lint (0 issues),
  full tests, race for internal/vulnscan and cmd/vuelta, and build — all exit 0.
  The same isolated-worktree Compose override described above was used.
- Existing review source/tree match the completed code; the single review remains
  `NO_BLOCKING_FINDINGS`. No second pass or post-review code change occurred.
- Native live evidence remains final Linux CI `46178014473`, with real cold
  acquisition 1 followed by native hit 0 and the same validated DB timestamp.
  Binary identity/checksum and bounded handoff are retained in the private evidence.
- Fast-forwarded only local app/main from `39569c4` to `36ef129` after clean
  tracked/index guards; unrelated chart.svg remains untracked and untouched.
  No default remote branch, release, worker pin, routine or production changed.
- Completion creates this long record and its short summary, rebuilds the done
  index and removes only the matching WIP original. Unrelated workspace changes
  and the existing task worktree are preserved.

## Done When

- [x] Successful package and explicit-image JSON exposes actual DB timestamp,
  native cache identity/status and acquisition attempt counts with documented scope.
- [x] Separate native invocations reuse a valid shared database with hit/zero-attempt
  evidence; a fresh isolated live runner shows a real cold acquisition then a hit.
- [x] Freshness/integrity/retry/cancellation regressions and failure JSON pass;
  missing observations cannot claim freshness or zero network activity.
- [x] All configured Docker gates pass and output compatibility is covered.
- [x] A single evidence-only review finds no confirmed blocker/high against this
  contract; the diff stays within budget and no secret/production access is added.
- [x] Worker handoff records exact source/binary identities and known evidence limits;
  no worker pins, routine settings, publishing or deployment changed in this task.

## Related

- [Image scan live acceptance](../../product/architecture/image-scan-live-acceptance.md).
- Consumer task: maintenance-worker workspace,
  `docs/wip/27-11-26-app-server-maintenance-shared-scanner-cache.md`.

[Short summary](../short/28-11-26-app-scanner-database-cache-evidence.md)
