**Commits:**
- app `b88de90` — "fix: harden pnpm scanner boundaries"

---
type: task
status: todo
project: app
created: 2026-07-27
area:
  - scanning
  - node
  - containers
related_code:
  - app/internal/ecosystems/adapters.go
  - app/internal/updater
  - app/internal/toolchain
  - app/scanner-images/node-pnpm.Dockerfile
  - app/acceptance/corpus.example.yaml
related_docs:
  - docs/product/architecture/ecosystem-adapters.md
source:
  kind: observation
---

# 5. Harden Pnpm Candidate Scanning And Toolchain Builds

**Order:** 5 of 7.

**Depends on:** rerun after
`27-07-26-app-scan-flexibility-01-corpus-result-contracts`.

## Goal

Make pnpm candidate scanning tolerant of supported pnpm output variations and
make exact-version scanner image failures structured, diagnosable and
recoverable without hiding real incompatibilities.

## Context

The stable corpus found two distinct failures:

- pnpm output began with non-JSON text and the adapter returned
  `invalid character 'E' looking for beginning of value`;
- an exact-version embedded scanner image failed during `npm install -g pnpm`
  and exposed only a truncated BuildKit tail.

Both currently collapse into generic candidate-stage partials, making it hard
to distinguish a parser regression, package-manager error, registry failure or
unsupported version.

## Implementation Steps

1. Define the supported pnpm commands and JSON schemas by pnpm version family.
   Keep stdout structured output separate from bounded stderr diagnostics.
2. Validate the structured payload shape before decoding candidates and return
   stable typed errors for non-JSON output, package-manager failure and schema
   mismatch.
3. Preserve a bounded sanitized diagnostic that includes the pnpm exit code and
   useful first/last stderr context without exposing environment or arbitrary
   project output.
4. Preflight requested pnpm versions against the approved embedded build
   policy. Distinguish an unavailable version from registry/network and
   Docker-build failures.
5. Reuse successfully built digest-addressed scanner images and avoid repeated
   builds during one corpus run.
6. If a project-declared pnpm version cannot be built, return a precise
   `package_updates: unavailable` capability with remediation; never silently
   substitute an incompatible manager for update planning.
7. Keep containers non-root, egress-restricted and free of project lifecycle
   script execution.

## Definition Of Done

- [x] Supported pnpm output is parsed across the declared version matrix.
- [x] Text on stderr does not corrupt JSON parsing from stdout.
- [x] Non-JSON stdout and schema drift produce distinct bounded typed errors.
- [x] Image build failures identify version and failure category without
      leaking environment or unbounded logs.
- [x] Successful images are reused by immutable identity.
- [x] Unsupported/incompatible pnpm remains a structured partial capability,
      while parser regressions remain corpus failures.
- [x] The unhead and gperdomor corpus layouts have deterministic regression
      coverage.

## Regression Tests

- Golden outputs cover supported pnpm schema versions, stderr notices,
  non-JSON stdout, truncated JSON and unexpected fields.
- Fake builder tests cover cache hit, missing version, registry failure,
  BuildKit failure and cancellation cleanup.
- Container tests verify non-root execution, disabled lifecycle scripts,
  bounded output and approved egress.
- Repeated corpus-case fixtures return identical classifications.

## Traceability

`unhead` parse failure + `gperdomor/oss` scanner-image build failure → typed
pnpm boundary → deterministic candidate scanning and actionable partials.

## Completion Verification

- `docker compose run --rm test`
- `docker compose run --rm race`
- `docker compose run --rm lint`

[Short summary](../short/27-07-26-app-scan-flexibility-05-pnpm-scanner-robustness.md)
