---
type: done_short
status: done
project: app
created: 2026-07-17
area:
  - testing
  - acceptance
  - compatibility
  - containers
related_code:
  - app/internal/toolchain
  - app/internal/updater
  - app/scanner-images
  - app/acceptance
---

# Add real-engine scan acceptance matrix

**Commits:**
- app `9418fd3` — "feat: add toolchain capability profiles and self-contained scanner images"

## What Changed

- Added a manual/networked real-engine acceptance suite
  (`scripts/real-engine-acceptance.sh`, `app/acceptance/`) that runs the
  production binary and real, pinned scanner images through the real Docker
  boundary and egress proxy — no fake Docker runner on the happy path.
- Verified end-to-end on Docker Desktop macOS arm64 for node/pnpm, node/npm,
  python/poetry, and python/uv: `config validate → scan → snapshot →
  update --dry-run`, including negative egress/profile-drift cases and a
  clean-worktree assertion.
- Found and fixed several real compatibility bugs invisible to mocked tests:
  a Dockerfile `ARG` scoped to the wrong build stage, a version-check regex
  that could never match real tool output, tool notices corrupting strict
  JSON parsing, `uv`'s read-only-incompatible lock write during scan and its
  nested candidate JSON shape, and `poetry`/`uv` update commands silently
  failing against an exact manifest pin instead of rewriting it.

Not in scope here, split into their own tasks: Linux Docker Engine smoke
(`17-07-26-app-linux-engine-scan-smoke.md`), publishing scanner images to a
released registry (`17-07-26-app-self-contained-package-scanner-images.md`),
and node/bun + python/pip-tools scanning gaps
(`17-07-26-app-node-bun-and-pip-tools-scan-gaps.md`).

[Full plan](../long/17-07-26-app-real-engine-scan-acceptance-matrix.md)
