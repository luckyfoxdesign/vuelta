---
type: bug
status: todo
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

# Retry Trivy DB download on textual gateway errors without a numeric status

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

- [ ] `Bad Gateway`, `Service Unavailable` and `Gateway Timeout` without a
  numeric code are classified as `transient_transport` and retried.
- [ ] Table tests cover these texts. Existing cases (`authorization`,
  `integrity`, `artifact_unavailable`, a truly corrupt DB → `invalid_database`)
  keep their categories.
- [ ] `docker compose run --rm test` and `lint` pass.
