---
type: done_long
status: done
project: app
created: 2026-07-17
area:
  - cli
  - scanning
  - observability
  - security
related_code:
  - app/cmd/vuelta
  - app/internal/scheduler
  - app/internal/updater
  - app/internal/vulnscan
  - app/internal/dockerexec
  - app/internal/localexec
  - app/internal/safeerr
  - app/internal/logging
related_docs:
  - docs/done/long/15-07-26-app-cli-ux-redesign-c-scan-snapshots.md
source:
  kind: observation
---

**Commits:**
- app `73fdb9b` — "feat: report independent scan stages and safe command diagnostics"
- app `f7935a8` — "fix: recognize findings and partial scan statuses in the scheduler"

# Report scan stages and safe actionable diagnostics

**Status:** done
**Last checked:** 2026-07-17

## Goal

Сделать package и vulnerability scans независимыми observable stages. При
частичном сбое сохранять успешные findings и выдавать безопасную actionable
причину вместо общего `docker command failed` или противоречивого `clean`.

## Context

В живом scan Trivy успешно нашёл две CVE, после чего npm scanner упал. Human
output сообщил target `failed`, а отдельный vulnerability-only запуск напечатал
`clean (2 vulnerabilities)`. Docker boundary намеренно скрывает argv/output,
но вместе с потенциально чувствительными данными скрывает exit code и полезную
ошибку `Permission denied`.

Ранее реализованные partial results относятся главным образом к batch targets.
Нужна такая же формальная модель внутри одного target.

## Implementation Steps

1. Ввести stage results для preflight, vulnerability scan, candidate scan,
   release-age verification и snapshot creation со статусами
   `succeeded|failed|skipped|not_requested`.
2. Определить overall states (`ready`, `clean`, `findings`, `partial`, `failed`)
   без противоречий. Наличие vulnerability не может отображаться как `clean`.
3. Сохранять успешные CVE/candidate results при независимом stage failure.
   Snapshot создаётся только если все обязательные package/update gates
   успешны; partial result не должен становиться применимым snapshot.
4. Расширить hardened command errors безопасными полями: operation/stage,
   normalized reason, exit code, timeout/cancellation/output-limit category и
   bounded redacted stderr tail. Не включать environment, credentials, project
   contents или uncontrolled full command.
5. Добавить stable error codes/hints для endpoint, egress, image/platform,
   permission/user, unsupported tool flag, parse и policy failures.
6. Синхронизировать human/JSON output, exit-code precedence, scheduler policy и
   structured logs. JSON всегда остаётся валидным при partial result.

## What Was Implemented

- New `internal/safeerr` package: credential-pattern redaction, a
  bounded-and-redacted `Tail` helper, and a stable `Category` classification
  (`timeout`, `cancelled`, `output_limit`, `permission`, `endpoint`, `egress`,
  `image_platform`, `unsupported_flag`, `unknown`) derived only from output a
  boundary already captured under its own size limits.
- `internal/dockerexec.CommandError` now carries the child exit code and a
  bounded redacted stderr tail (`ExitCode()`, `SafeDetail()`, `Category()`);
  its top-level `Error()` string is unchanged (still the generic, argv-free
  `"docker command failed"`). A package-level `Classify(err)` derives
  category/exit code/detail for any error returned by `Run`, including
  `OutputLimitError` and context timeout/cancellation.
- `internal/localexec` gained the mirrored `Classify(err, result)` for
  host-local tool failures and non-zero exits.
- `cmd/vuelta/scan.go`'s `scanOneTarget` now records five independent stages
  (`preflight`, `vulnerability`, `candidate`, `release_age`, `snapshot`) with
  `succeeded|failed|skipped|not_requested` in a new `Stages` JSON field.
  Overall status gained `findings` (vulnerabilities/candidates present, no
  snapshot, no failure — `finalizeCleanOrFindings` promotes the default
  `clean` the moment either is non-empty) and `partial` (a later stage failed
  after an earlier data-producing stage — vulnerability or candidate —
  already succeeded; `hasSucceededDataStage` decides `partial` vs `failed` in
  `failedScanResult`, and prior results are never cleared).
- `jsonCommandError` gained `stage`, `category`, `exit_code`, and
  `stderr_tail`. `failedScanResult` populates them via
  `classifySubprocessError`, which tries `dockerexec.Classify` and then the
  new `localScanError` type (replacing the old code path that embedded raw,
  unbounded, unredacted stderr directly in the returned error string).
  Human output prints the stage list and, on failure, stage/category/exit
  code/bounded detail instead of only the message and hint.
- `internal/scheduler` decodes `scan --all --json` and previously rejected
  any status outside `ready|clean|failed` as `invalid_scan_result`. Fixed in
  a follow-up commit to recognize `findings` (counted like `clean`, nothing
  to update) and `partial` (counted like `failed`, keeps the existing
  stop-policy/`scan_failed` semantics) — otherwise every scheduled run
  touching a project with vulnerability-only findings or a partial
  per-target failure would have started erroring after this change shipped.

## Definition Of Done

- [x] Успешные vulnerability findings сохраняются, если candidate stage упал.
- [x] `clean` означает отсутствие findings/candidates и успешность всех
  requested stages.
- [x] Partial target имеет отдельный status и per-stage details в human/JSON.
- [x] Snapshot не создаётся после failed/unverified mandatory gate (unchanged
  pre-existing invariant; covered by the new partial/failed regression tests).
- [x] Container failure показывает safe category, exit code и actionable hint;
  секреты и unbounded output не раскрываются.
- [x] Batch partial и per-target stage partial имеют согласованную семантику и
  документированный exit-code precedence (`partial` counts toward
  `summary.Failed` exactly like `failed`, both in `cmd/vuelta` and in
  `internal/scheduler`).

## Known Gap

Implementation step 5 asked for stable categories covering `parse` and
`policy` failures too. Those two are not modeled as `safeerr.Category`
values: parse failures (malformed scanner JSON) and policy failures
(invalid config/policy file) are Vuelta's own validation errors, not
`dockerexec`/`localexec` command-boundary errors, so they don't flow through
`classifySubprocessError` — they remain distinguishable via the existing
top-level `code` field (for example `policy_invalid`, `config_invalid`) but
get no `category`. Extending `safeerr.Category` to cover them would require
touching `internal/vulnscan`/`internal/updater` parsing paths, deliberately
left out of this pass to keep the change scoped to the command-boundary
diagnostics the live-scan bug actually needed.

## Regression Tests

- `internal/safeerr`: redaction of token/bearer/password/userinfo patterns,
  bounded `Tail`, and `ClassifyDetail` heuristics.
- `internal/dockerexec`: a real subprocess exercising `runCommand`'s error
  path confirms the top-level message stays generic while `Classify` returns
  the correct exit code, category, and redacted (not leaked) detail; also
  covers `OutputLimitError`, deadline, and cancellation classification, and
  that an uncaptured stderr stream never surfaces a detail.
- `internal/localexec`: `Classify` for a non-zero exit and for
  `OutputLimitError`/context errors.
- `cmd/vuelta`: `finalizeCleanOrFindings` state transitions,
  `failedScanResult` partial-vs-failed decision with vulnerabilities
  preserved, `classifySubprocessError` wired through both a real
  `dockerexec.CommandError` chain and `localScanError`, and a JSON-envelope
  test asserting `clean` never coexists with findings across
  clean/findings/scan_only/ready/partial/failed results plus the
  partial-drives-exit-1 precedence.
- `internal/scheduler`: a new `scan-findings-and-partial.json` fixture proves
  `findings`/`partial` no longer trip `invalid_scan_result` and bucket into
  `Findings`/`ScanFailed` as intended.

## Verification

- `docker compose run --rm test`
- `docker compose run --rm race`
- `docker compose run --rm lint`

## Related

- Existing batch contract:
  `docs/done/long/15-07-26-app-cli-ux-redesign-c-scan-snapshots.md`

[Short summary](../short/17-07-26-app-scan-stage-results-diagnostics.md)
