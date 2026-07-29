# Expand And Centralize Python Runtime Support

**Commits:**
- app `24d004c` — "feat: centralize Python runtime support"

## What Changed

- Added one immutable reviewed Python runtime policy for CPython 3.10 through
  3.14, with lifecycle context and Python 3.12 retained as the explicit
  no-constraint fallback.
- Routed Poetry, uv, pip-tools, and requirements runtime selection,
  diagnostics, base-image construction, and catalog-driven tests through that
  policy.
- Added Python 3.10 and 3.14 boundary fixtures plus acceptance coverage for all
  four adapters without widening scanner input, egress, or container
  hardening.
- Verified scanner image builds and structured candidate scans on
  `linux/amd64` and `linux/arm64`; the production boundary matrix passed on
  Docker Desktop arm64.
- Added generated policy tables to the architecture and local runbook, with a
  failing drift check and explicit Python 3.10 EOL review rule.
- Passed the full Docker test suite, race detector, real-engine acceptance,
  and golangci-lint.

[Full plan](../long/29-07-26-app-expand-and-centralize-python-runtime-support.md)
