---
type: done_short
status: done
project: app
created: 2026-07-19
---

# Self-contained package scanner images

**Commits:**
- app `2782464` — "feat: validate self-contained scanner images"

## What Changed

- Embedded npm, pnpm, Poetry, and uv scanner inputs are built locally on demand and pinned to immutable local image IDs.
- Newly built defaults must match their declared platform and non-root user, then pass an exact-version hardened startup probe before receiving a reusable cache tag.
- Live scans execute installed scanner binaries directly under read-only, no-network/noexec, capability-dropped constraints without runtime package downloads.
- Release-age stages now distinguish `verified`, `unverified`, and `failed`, preserving fail-open scan diagnostics while updates remain fail-closed.
- The controlled refresh procedure documents digest/platform inspection, advisory review, version updates, and real-engine command smoke coverage.
- Docker test, race, and lint suites passed; the earlier real-engine npm/pnpm/Poetry/uv matrix remains the end-to-end acceptance evidence.

[Full plan](../long/17-07-26-app-phase1-3-self-contained-package-scanner-images.md)
