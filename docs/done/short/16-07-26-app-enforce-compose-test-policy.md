---
type: done_short
status: done
project: app
created: 2026-07-16
---

# Enforce Compose Test Policy On The Executed Model

**Commits:**
- app `2a30fed` — "fix: enforce validated compose test model"

## What Changed

- Replaced partial Compose policy parsing with a strict, fail-closed allowlist and normalized execution model.
- Require digest-pinned images and runtime hardening; reject build, interpolation, host access, sockets, unsafe run arguments, and unknown fields.
- Added regression fixtures for build/SSH/additional contexts, interpolation, weakened security options, and unknown service fields.

[Full plan](../long/16-07-26-app-enforce-compose-test-policy.md)
