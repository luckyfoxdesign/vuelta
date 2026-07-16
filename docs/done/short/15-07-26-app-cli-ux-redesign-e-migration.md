# CLI automation migration and legacy removal

**Commits:**
- app `ba99174` — "feat: migrate scheduler to explicit cli workflow"

## What Changed

- Added the separate `vuelta-scheduler` binary, which parses versioned scan/update JSON envelopes without a shell and emits one aggregate JSON report.
- Added explicit continue/stop and report/fail policies with coverage for clean projects, partial scans, findings exit code 5, update failures, cancellation, duplicate snapshots, and independent continuation.
- Migrated systemd and launchd examples to one `scan --all --json` followed by one `update --yes --json SNAPSHOT_ID` per ready result; renamed the launchd plist accordingly.
- Removed `run`, all legacy `package ...` command forms, dual-skip flags, `--json-logs`, dead parsing, help entries, and compatibility tests.
- Updated build targets, README, config examples, runbooks, repo context, and the generated project map to the final command tree.
- Verified Docker tests, race detection, lint, builds, Linux cross-builds, stale-form searches, diff checks, and plist validation.

[Full plan](../long/15-07-26-app-cli-ux-redesign-e-migration.md)
