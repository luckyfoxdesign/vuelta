---
type: done_long
status: done
project: app
created: 2026-07-28
area:
  - acceptance
  - cli
  - reliability
related_code:
  - app/scripts/corpus-scan.sh
  - app/cmd/vuelta-corpus/main.go
  - app/cmd/vuelta-corpus/main_test.go
  - app/internal/corpus/errors.go
  - app/internal/corpus/scanner.go
  - app/internal/corpus/scanner_test.go
  - app/internal/corpus/report.go
  - app/internal/corpus/report_test.go
  - app/internal/corpus/runner.go
  - app/internal/corpus/runner_test.go
  - app/README.md
source:
  kind: discussion
---

**Commits:**
- app `9bf266a` — "feat: add configurable corpus timeout"

# Add A Configurable Corpus Case Timeout

**Status:** done
**Last checked:** 2026-07-29

## Goal

Allow an operator to override the corpus harness's five-minute per-pass timeout
for intentionally large diagnostic runs while keeping the current bounded
default.

## Context

`internal/corpus/scanner.go` hardcoded a five-minute scan timeout, and
`internal/corpus/report.go` hardcoded the corresponding human reason. The
`gperdomor-oss-pnpm-workspace` case reached that limit twice in corpus run
`20260728-131617`.

The override is an acceptance-harness control. It must not hide the need for
stage-level deadlines inside production scanning and must not silently make
normal regression runs unbounded.

`vuelta-corpus` is a local-only test tool, so its scan subcommand uses the
concise `--timeout` flag. This does not add a timeout option to the production
`vuelta` CLI or its configuration.

## Interface

```text
scripts/corpus-scan.sh ROOT --case NAME --timeout 10m
scripts/corpus-scan.sh ROOT --only-failed REPORT --timeout 10m
```

The default remains five minutes.

## Implementation Steps

1. Add `--timeout DURATION` to the local-only `vuelta-corpus scan` option
   parsing and the wrapper usage/help documentation.
2. Parse duration strictly, reject zero/negative values and enforce a
   documented upper bound so accidental values cannot create an effectively
   unbounded run.
3. Inject the selected value into `ProductionScanner` instead of using mutable
   package-global state; preserve five minutes when the flag is omitted.
4. Replace hardcoded timeout wording with a typed error/result that carries the
   effective duration.
5. Record the effective case timeout in the structured report and include a
   non-default override in reproduction commands.
6. Test defaulting, valid overrides, invalid values, upper-bound rejection,
   timeout classification and sequential continuation after a timeout.
7. Document that this flag controls each corpus pass, not the entire harness
   and not individual production scan stages.

## Definition Of Done

- [x] `--timeout 10m` changes the deadline for every selected corpus pass.
- [x] Omitting the flag preserves the current five-minute behavior.
- [x] Invalid, zero, negative and excessive values fail before preflight.
- [x] JSON and Markdown reports state the effective timeout without hardcoded
      five-minute wording.
- [x] Reproduction commands preserve a non-default override.
- [x] A timed-out case does not stop later cases and does not leave owned Docker
      resources behind.
- [x] README examples and CLI usage are updated.

## Implementation

- Added strict local `--timeout DURATION` parsing with a five-minute default and
  a 24-hour maximum.
- Passed the effective duration through the harness and every scanner request
  without mutable package-global state.
- Added a typed timeout error carrying the effective duration.
- Recorded `case_timeout` in JSON reports and the per-pass timeout in Markdown.
- Preserved non-default overrides in reproduction commands.
- Added coverage for parsing, defaulting, timeout execution, classification,
  sequential continuation, report output and cleanup.

## Verification

- `docker compose run --rm test`
- `docker compose run --rm race`
- `docker compose run --rm lint`
- `git diff --check`

The full test, race and lint suites passed. No live networked corpus run was
performed for this local harness-control change.

## Related

- Product-stage boundedness:
  `docs/done/long/28-07-26-app-pnpm-candidate-scan-timeout.md`

---
[Short summary](../short/28-07-26-app-corpus-configurable-case-timeout.md)
