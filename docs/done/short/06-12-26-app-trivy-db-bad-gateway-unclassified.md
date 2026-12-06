---
type: done_short
status: done
project: app
created: 2026-12-06
---

# Retry Trivy DB download on textual gateway errors without a numeric status

**Commits:**
- app `71426b6` — "fix: retry Trivy DB download on textual gateway errors"
- app `115732c` — "Merge pull request #3 from luckyfoxdesign/fix/trivy-db-gateway-retry"

## What Changed

- `classifyDatabaseFailure` classifies `Bad Gateway`, `Service Unavailable` and
  `Gateway Timeout` without a numeric code as `transient_transport`, so the DB
  download is retried (up to 3 attempts) instead of failing as `invalid_database`.
- Authorization, integrity and artifact checks keep precedence; attempts, backoff,
  egress and TLS are unchanged.
- 4 table-test rows; without the fix exactly the 3 textual rows fail. Docker
  test/lint/build/race green.
- Branch `fix/trivy-db-gateway-retry` is based on `task/scanner-database-cache-evidence`
  and was merged via PR #3 (`115732c`).

[Full plan](../long/06-12-26-app-trivy-db-bad-gateway-unclassified.md)
