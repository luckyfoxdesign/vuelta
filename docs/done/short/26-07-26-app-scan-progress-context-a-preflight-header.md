# Scan Preflight Header And Elapsed Time

**Commits:**
- app `d373f8f` — "feat: show scan preflight context"

## What Changed

- Moved project/config context ahead of long-running scan stages and added always-visible detected and selected stack details without polluting report stdout or `--json`.
- Preserved already-computed stack discovery in `config.detected_stacks` for both created and reused project configs, without adding another detection pass.
- Added scanner and package-manager names to phase labels, plus `[k/N project]` context for `--all`.
- Added an elapsed timer after a three-second threshold while preserving clean non-TTY output and full spinner-line cleanup.
- Added regression coverage for output ordering, JSON compatibility, single/multi-stack detection, drift warnings, phase labels, and elapsed rendering.
- Verified with `docker compose run --rm lint`, `test`, and `race`.

---
[Full plan](../long/26-07-26-app-scan-progress-context-a-preflight-header.md)
