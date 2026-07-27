# Align Corpus Result Contracts With CLI Scan Semantics

**Commits:**
- app `81d4550` — "fix: align corpus scan result contracts"

## What Changed

- Canonicalized corpus scan statuses around the serialized `scan_only` value and reject the former hyphenated spelling.
- Added typed diagnostic severity so informational requirements-line diagnostics remain visible without failing successful scan-only results.
- Made expected partial classification validate exit code, status, exact capability reason codes, structured errors, and explicitly allowed failed stages as one contract.
- Made every CLI result report `package_updates` as `available`, `scan_only`, or `unavailable`, with stable reason codes for degraded states.
- Excluded preflight-only, incomplete, and manifest-incompatible reports from regression and performance baselines with explicit warnings.
- Preserved schema-1 report readability and added offline requirements/Bun fixtures plus full Docker test, race, lint, and hermetic scanner coverage.

[Full plan](../long/27-07-26-app-scan-flexibility-01-corpus-result-contracts.md)
