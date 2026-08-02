# Verify profile 04 — report a stale verification base image

**Commits:**
- app `8a5fd80` — "feat: report stale verification image"

## What Changed

- Added a non-mutating `scan` check that reads the pinned verification image
  through the production fail-closed Compose model and compares it with the
  current upstream tag digest.
- Added one actionable `verification_base_image_stale` warning per affected
  project in both compact text and structured JSON output without changing
  scan or update success behavior.
- Made missing profiles, registry failures, and invalid resolver responses
  quiet so they cannot create false drift claims or fail a scan.
- Added `vuelta project verify init --refresh-image`, which atomically changes
  only the existing validated image digest while preserving the rest of the
  Compose file and its permissions.
- Added regression coverage for matching and stale digests, missing profiles,
  registry failures, read-only scan behavior, text/JSON output, and the
  explicit refresh flow. Docker test, race, lint, and build checks pass.

[Full plan](../long/01-08-26-app-verify-profile-04-image-digest-staleness.md)
