# Scan Step Counters (k Of N) Through A Progress Callback

**Commits:**
- app `5456b13` — "feat: show scan step counters"

## What Changed

- Added synchronous, optional progress callbacks to vulnerability and candidate scanners without coupling `internal/*` to the CLI.
- Image scans now report the input-build phase and exact `k/N` counters for each image/platform Trivy invocation.
- Package scans now report the current sub-scanner and its position, including mixed package-manager and Docker scans.
- Spinner labels update in place under a mutex without restarting the animation goroutine; non-animated output remains line-oriented.
- Preserved `--all` project prefixes and kept step progress out of JSON output, scan results, snapshots, and exit codes.
- Added ordering, nil-callback, non-TTY, spinner lifecycle, and concurrent race coverage.

[Full plan](../long/26-07-26-app-scan-progress-context-b-step-counts.md)
