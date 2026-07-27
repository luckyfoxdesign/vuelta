**Commits:**
- app `81d4550` — "fix: align corpus scan result contracts"

---
type: task
status: todo
project: app
created: 2026-07-27
area:
  - testing
  - scanning
  - diagnostics
related_code:
  - app/internal/corpus/report.go
  - app/internal/corpus/runner.go
  - app/internal/corpus/manifest.go
  - app/internal/corpus/report_test.go
  - app/internal/corpus/runner_test.go
  - app/acceptance/corpus.example.yaml
  - app/cmd/vuelta/scan.go
source:
  kind: observation
---

# 1. Align Corpus Result Contracts With CLI Scan Semantics

**Order:** 1 of 7; removes false failures before adapter regressions are
evaluated.

## Goal

Make the real-world corpus verdict reflect the public CLI contract exactly:
successful scan-only and explicitly allowed partial results pass, while genuine
stage failures, malformed output and unexpected capability loss remain red.

## Context

The stable corpus run on 2026-07-27 exposed contract mismatches rather than
project failures:

- CLI emits `scan_only`, while corpus classification accepts `scan-only`;
- every diagnostic is treated as fatal even when it describes a skipped
  unsupported requirement line and useful candidates remain available;
- expected Bun `partial` results are rejected on a failed stage before the
  explicit exit/status/capability contract is checked;
- the expected `package_updates: unavailable` capability is not always present
  when candidate discovery fails;
- a full run is compared with a preceding infrastructure-only preflight report,
  causing misleading `new failures`.

This task must not turn the harness into a permissive known-failure list. An
expected degradation passes only when the complete structured contract matches.

## Implementation Steps

1. Define one canonical set of scan result status values and use the serialized
   CLI values (`clean`, `ready`, `findings`, `scan_only`, `partial`) in corpus
   parsing, manifest validation and tests.
2. Give structured diagnostics an explicit severity or equivalent typed
   disposition. Informational unsupported-line diagnostics must remain visible
   without failing a scan; error diagnostics must still fail stable cases.
3. Reorder partial classification so an explicitly declared contract validates
   exit code, status, capabilities and reasons as one unit before generic stage
   rejection. Unexpected partials and unmatched failed stages remain failures.
4. Ensure the CLI envelope always reports the `package_updates` capability when
   it is available, scan-only or unavailable. Use stable reason codes for
   matching; do not rely only on human message substrings.
5. Keep CLI process success separate from corpus verdict: exit `0` must still
   fail for malformed envelopes or typed fatal diagnostics.
6. Mark reports eligible for performance/regression comparison only when they
   contain a completed stable case set compatible with the current manifest.
   Infrastructure-only reports must not become baselines.
7. Update the stable manifest only where the intended public contract changes;
   do not encode observed bugs as allowed outcomes.

## Definition Of Done

- [ ] `scan_only` is recognized consistently across CLI JSON, corpus manifests
      and classifier tests.
- [ ] Non-fatal requirements diagnostics remain reported but do not alone fail
      an otherwise valid scan-only result.
- [ ] Both Bun cases pass only when they return the exact declared
      `partial`/exit-6/capability-unavailable contract.
- [ ] A partial result with a missing or mismatched capability still fails.
- [ ] A real failed stage outside an explicit partial contract still fails.
- [ ] Infrastructure-only or incomplete previous reports are excluded from
      `new failures`, `fixed` and performance comparisons with an explicit
      warning.
- [ ] Report JSON remains bounded, sanitized and backward-readable or receives
      a documented schema-version increment.

## Regression Tests

- Table tests cover every canonical status, underscore/hyphen regression,
  diagnostic severities and unexpected values.
- Expected-partial tests cover exact match, wrong exit, wrong status, missing
  capability, wrong reason code and an additional unrelated failed stage.
- Requirements envelope fixtures contain candidates plus informational
  diagnostics and remain a pass.
- Baseline tests cover full-to-full comparison, preflight-only previous report,
  manifest mismatch and incomplete stable selection.
- A corpus-focused Docker test runs the requirements and Bun contract fixtures
  without network access.

## Traceability

`2026-07-27 stable corpus run` → false status/diagnostic/partial verdicts →
canonical structured result contract → trustworthy corpus exit code.

[Short summary](../short/27-07-26-app-scan-flexibility-01-corpus-result-contracts.md)
