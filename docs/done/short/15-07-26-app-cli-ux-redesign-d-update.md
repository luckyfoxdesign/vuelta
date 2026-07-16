# Deliberate single-snapshot updates

**Commits:**
- app `0325b8b` — "feat: add deliberate snapshot updates"

## What Changed

- Added `update SNAPSHOT_ID` with exactly one format-2 snapshot, flags on either side of the ID, deterministic plans, and explicit confirmation.
- Enforced snapshot, target, input, policy, gate, candidate, and release-age validation before environment checks or writes.
- Added independent `--yes`, `--no-input`, `--json`, `--dry-run`, `--allow-scripts`, and `--allow-unverified-release-age` behavior with structured outcomes.
- Added container-only workspace execution through the existing sandbox, security, test, commit, and push pipeline.
- Added adhoc container and explicit local execution using a private writable copy, restricted atomic manifest/lock copy-back, concurrent-change detection, and no project tests.
- Added bounded cancellation cleanup, partial post-action reporting, architecture guidance, and security-focused regression coverage.
- Verified Docker tests, race detection, and lint checks.

[Full plan](../long/15-07-26-app-cli-ux-redesign-d-update.md)
