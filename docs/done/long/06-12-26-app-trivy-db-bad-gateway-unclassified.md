---
type: done_long
status: done
project: app
created: 2026-12-06
area:
  - scanner
  - reliability
related_code:
  - app/internal/vulnscan/database.go
source:
  kind: observation
---

**Commits:**
- app `71426b6` — "fix: retry Trivy DB download on textual gateway errors"
- app `115732c` — "Merge pull request #3 from luckyfoxdesign/fix/trivy-db-gateway-retry"

# Retry Trivy DB download on textual gateway errors without a numeric status

**Status:** done — merged into `task/scanner-database-cache-evidence` via PR #3 (`115732c`); CI `linux` green
**Last checked:** 2026-12-06

Observed during the worker's cloud probe for the routine scanner CA adoption
(`maintenance-worker-workspace` task `03-12-26-app-04-routine-scanner-ca-adoption`,
2026-12-03). Behind the cloud egress proxy, `trivy image --download-db-only`
fetched the `trivy-db` manifest and then failed the layer download with
`Bad Gateway`, without a numeric HTTP code in the text. Vuelta reported
`invalid_database` and did not retry. The routine's domain allowlist was the
actual cause in that case; once fixed, the probe passed (`scan_exit=5`).

## Cause

`classifyDatabaseFailure` (`app/internal/vulnscan/database.go`) treats a failure
as `transient_transport` only if it contains a numeric `408`/`429`/`5xx` status or
one of a fixed set of transport phrases. Textual gateway/proxy statuses such as
`Bad Gateway`, `Service Unavailable` and `Gateway Timeout` fall through to the
`default` branch and become `invalid_database`. Only `transient_transport` is
retried, so a single proxy hiccup fails the scan. The category also points
operators to the cache instead of the network.

## Goal

Textual upstream/proxy unavailability is reported as `transient_transport` and
retried within the existing attempt limit and backoff.

## Non-goals

No changes to the attempt count, backoff, egress policy, TLS verification or
database freshness rules. Do not classify authorization, integrity or
artifact-missing failures as transient. Raw proxy diagnostics stay out of output.

## Done When

- [x] `Bad Gateway`, `Service Unavailable` and `Gateway Timeout` without a
  numeric code are classified as `transient_transport` and retried.
- [x] Table tests cover these texts. Existing cases (`authorization`,
  `integrity`, `artifact_unavailable`, a truly corrupt DB → `invalid_database`)
  keep their categories.
- [x] `docker compose run --rm test` and `lint` pass.

## Verification Evidence — 2026-12-06

Branch `fix/trivy-db-gateway-retry` from `origin/task/scanner-database-cache-evidence`
(`3a36bf0`), independent of PR #2 (no shared files).

- `classifyDatabaseFailure` treats `bad gateway`, `service unavailable` and
  `gateway timeout` as `transient_transport`. Authorization, integrity and
  artifact checks still run first. Diff: 2 files, +8/−1.
- `TestTrivyDatabaseRetryClassification`: three textual-status rows expect
  `transient_transport` and 3 attempts; `unauthorized: bad gateway` stays
  `authorization` after 1 attempt; the corrupt-metadata row stays `invalid_database`.
- With the production change reverted, exactly the three new textual rows fail.
- Docker (`--env-file /dev/null`): `test`, `lint` (0 issues), `build` and
  `race go test -race ./internal/vulnscan` exit 0.

[Short summary](../short/06-12-26-app-trivy-db-bad-gateway-unclassified.md)
