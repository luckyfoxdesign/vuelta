# Support Read-Only Npm Scans Without A Lockfile

**Commits:**
- app `88c292e` — "fix: support npm manifest-only scans"

## What Changed

- Detects a root `package.json` as Node/npm without requiring a lockfile.
- Runs safe manifest-capable read-only stages while reporting package updates
  as unavailable with the stable `lockfile_missing` reason.
- Keeps candidate discovery, snapshots, and mutation fail closed until exactly
  one supported npm lockfile is present.
- Supports both `package-lock.json` and `npm-shrinkwrap.json`, rejecting
  ambiguous lockfile combinations.
- Adds minimal-archive, idempotent onboarding, repeated-scan, corpus-contract,
  mutation-gating, and malformed-input regression coverage.

[Full plan](../long/27-07-26-app-scan-flexibility-03-npm-manifest-only-scan.md)
