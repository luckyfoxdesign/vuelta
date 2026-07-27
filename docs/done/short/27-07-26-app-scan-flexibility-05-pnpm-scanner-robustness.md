# Harden Pnpm Candidate Scanning And Toolchain Builds

**Commits:**
- app `b88de90` — "fix: harden pnpm scanner boundaries"

## What Changed

- Added strict pnpm 8–11 JSON contracts with isolated structured stdout,
  bounded redacted stderr excerpts, and stable parser/manager failure codes.
- Normalized Corepack integrity annotations without changing the requested
  semantic version and preflighted embedded version/lockfile compatibility.
- Classified unavailable versions, registry failures, BuildKit failures and
  cancellation as actionable structured package-update capabilities.
- Reused validated scanner images by content-addressed identity, kept pnpm
  lifecycle scripts disabled, and added golden, fake-builder and deterministic
  pinned-corpus regression coverage.

[Full plan](../long/27-07-26-app-scan-flexibility-05-pnpm-scanner-robustness.md)
