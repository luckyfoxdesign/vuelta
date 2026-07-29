---
type: done_long
status: done
project: app
created: 2026-07-28
area:
  - scanning
  - node
  - reliability
related_code:
  - app/acceptance/corpus.example.yaml
  - app/internal/corpus/manifest.go
  - app/internal/corpus/manifest_test.go
  - app/internal/ecosystems/pnpm.go
  - app/internal/ecosystems/pnpm_test.go
  - app/internal/ecosystems/testdata/pnpm
  - app/internal/updater/snapshot.go
  - app/internal/updater/updater_test.go
related_docs:
  - docs/done/long/27-07-26-app-scan-flexibility-05-pnpm-scanner-robustness.md
source:
  kind: observation
---

**Commits:**
- app `dcc7188` — "fix: support pnpm catalog corpus scans"

# Accept The Supported Pnpm Output Emitted By Unhead

**Status:** done
**Last checked:** 2026-07-29

## Goal

Make the pinned `unhead-pnpm-workspace` corpus case complete its candidate
stage without weakening validation of untrusted pnpm output.

## Context

Corpus run `20260728-131617` reproduced the same failure in both passes:

```text
package_output_schema_mismatch
parse pnpm update candidates: pnpm candidate output failed schema_mismatch validation
```

The scanner selected the approved `node/pnpm` profile with pnpm `11.15.1`,
completed vulnerability scanning, and failed only while decoding candidate
output. The earlier pnpm-hardening task deliberately kept schema drift
fail-closed, so this observation had to be investigated as a concrete output
shape rather than bypassed with permissive decoding.

## Findings

The failing output was not a new candidate JSON schema. Because the corpus
scenario omitted the reviewed `pnpm-workspace.yaml`, pnpm could not resolve
the root manifest's catalog dependencies and emitted:

```text
[ERR_PNPM_CATALOG_ENTRY_NOT_FOUND_FOR_SPEC] ...
```

The leading `[` made the existing decoder treat that bounded package-manager
error as a possible JSON array and report `schema_mismatch`.

The successful pnpm 11.15.1 catalog output keeps the existing reviewed object
schema and may omit `current`. `current` and `latest` become candidate data;
`wanted`, `isDeprecated`, and `dependencyType` remain type-checked metadata
that does not select the update target.

## Implementation

1. Allow the fixed corpus scenario to pass `--allow-project-config`, which
   admits the tracked `pnpm-workspace.yaml` only through the existing reviewed
   manager-config validation.
2. Permit that exact boolean flag in strict corpus scenario manifests without
   broadening arbitrary argument support.
3. Classify bracketed `[ERR_PNPM_*]` output as a package-manager failure and
   preserve the accepted pnpm exit code without retaining raw output.
4. Validate `current`, `latest`, and `wanted` as safe candidate-version strings
   while retaining the existing strict root, record, field, and type checks.
5. Add sanitized pnpm 11.15.1 success/error fixtures and decoder/updater
   regression coverage.

## Definition Of Done

- [x] Both real `unhead-pnpm-workspace` passes complete the candidate stage
      with `package_updates: available`.
- [x] Golden regressions cover pnpm 11.15.1 catalog success and the exact
      bracketed manager-error shape.
- [x] Malformed or unreviewed candidate-critical fields still fail closed with
      `package_output_schema_mismatch`.
- [x] Error output remains bounded and sanitized.
- [x] Existing pnpm 8–11 decoder and updater tests remain green.

## Verification

- `docker compose run --rm test go test ./internal/ecosystems ./internal/corpus ./internal/updater`
- `docker compose run --rm test`
- `docker compose run --rm race`
- `docker compose run --rm lint`
- `scripts/corpus-scan.sh /private/tmp/vuelta-corpus-unhead --case unhead-pnpm-workspace --timeout 10m`
  completed candidate scanning twice with 23 candidates per pass.

The final corpus command still returned exit 1 because the local Trivy database
cache could not refresh: Docker reported `no space left on device`. Both pnpm
candidate stages succeeded; no named volumes were removed.

---
[Short summary](../short/28-07-26-app-pnpm-unhead-schema-mismatch.md)
