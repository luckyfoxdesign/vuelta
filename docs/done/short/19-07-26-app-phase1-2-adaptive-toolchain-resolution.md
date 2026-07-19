---
type: done_short
status: done
project: app
created: 2026-07-19
---

# Adaptive toolchain resolution

**Commits:**
- app `79e0c0a` — "feat: add adaptive scanner toolchains"

## What Changed

- Node 20/22/24 and Python 3.11/3.12/3.13 package scanners now resolve from project metadata without requiring configured image digests.
- Reviewed scanner Dockerfiles and helpers are embedded in the binary, built through the hardened Docker boundary, and reused via a content-addressed local image cache.
- Compatible operator overrides take precedence and `config validate` reports `source=default|override` without persisting detected defaults into config.
- Unsupported constraints and build failures produce actionable per-workspace partial results while other workspaces continue scanning.
- Snapshot format 6 records the profile source, image identity, runtime, package-manager, scanner versions, platform, user, lock support, and capabilities for phase-2 drift enforcement.
- Full Docker tests, race tests, lint, and build passed; the final real-engine phase-1 matrix remains the separate phase1-9 gate.

[Full plan](../long/19-07-26-app-phase1-2-adaptive-toolchain-resolution.md)
