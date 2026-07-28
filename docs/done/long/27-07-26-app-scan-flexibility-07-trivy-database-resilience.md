**Commits:**
- app `041038d` — "feat: make Trivy database acquisition resilient"

---
type: task
status: todo
project: app
created: 2026-07-27
area:
  - scanning
  - vulnerability
  - reliability
related_code:
  - app/internal/vulnscan/vulnscan.go
  - app/internal/vulnscan/vulnscan_test.go
  - app/internal/egress
  - app/internal/scancontainer
  - app/internal/corpus/runner.go
source:
  kind: observation
---

# 7. Make Trivy Database Acquisition Resilient

**Order:** 7 of 7.

**Depends on:** no implementation dependency; placed last because the observed
failure was transient and affected one repeated pass.

## Goal

Prevent a transient Trivy vulnerability database download interruption from
turning an otherwise useful project scan into an opaque failure, while
preserving freshness, egress and integrity guarantees.

## Context

One repeated corpus pass failed while downloading the Trivy DB OCI artifact
from the approved registry with `unexpected EOF`; the preceding pass of the
same project completed the candidate stage. This is an external transient
failure, not evidence that the project is invalid.

## Implementation Steps

1. Classify Trivy DB acquisition separately from scanner execution and result
   parsing with stable categories such as transient transport, integrity,
   authorization, unavailable artifact and invalid database.
2. Add a small bounded retry policy with cancellation-aware backoff only for
   explicitly transient acquisition failures.
3. Reuse a previously verified fresh database through a Vuelta-owned cache or
   immutable artifact mechanism that cannot be poisoned by project input.
4. Validate freshness and integrity before reuse. Never fall back silently to
   an expired or partially downloaded database.
5. Make concurrent scans coordinate acquisition so they do not download or
   replace the same database simultaneously.
6. Preserve successful candidate/package results when vulnerability scanning
   remains unavailable; return a structured partial with a precise remediation
   and retry history summary.
7. Keep registry destinations allowlisted and output bounded; do not expose
   proxy settings, credentials or full transport logs.

## Definition Of Done

- [x] `unexpected EOF` and equivalent transient acquisition failures receive a
      bounded retry.
- [x] A verified fresh cached DB allows later scans to proceed without another
      download.
- [x] Expired, incomplete or integrity-invalid cache entries are never used.
- [x] Cancellation stops backoff/download and cleans partial Vuelta-owned
      artifacts.
- [x] Candidate results survive persistent vulnerability-stage unavailability
      as a structured partial result.
- [x] Authentication, policy and integrity failures are not retried as if they
      were transient.
- [x] No secrets or unbounded registry output enter CLI or corpus reports.

## Regression Tests

- Fake transport covers truncated body then success, repeated EOF, timeout,
  authorization failure, digest mismatch and cancellation.
- Cache tests cover fresh hit, expired entry, partial write, atomic replacement
  and concurrent acquisition.
- Stage integration confirms candidate success plus vulnerability unavailable
  produces the intended partial envelope.
- Corpus fixture reproduces the nested requirements scan without requiring live
  registry access.

## Traceability

`anp-examples` second-pass Trivy DB `unexpected EOF` → typed acquisition and
verified cache/retry policy → stable vulnerability-stage availability.

[Short summary](../short/27-07-26-app-scan-flexibility-07-trivy-database-resilience.md)
