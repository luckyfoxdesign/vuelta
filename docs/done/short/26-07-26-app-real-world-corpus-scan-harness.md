# Real-World Corpus Scan Harness

**Commits:**
- app `40a9fd0` — "feat: add real-world corpus scan harness"

## What Changed

- Added a Docker-only manual harness that scans exactly 20 pinned public GitHub projects and can discover up to five non-blocking candidates.
- Added strict manifest validation, safe shallow fetches, immutable source caching, fresh per-case worktrees, license/size/marker checks, and scanner preflight.
- Added onboarding, repeat-scan, stack-switch, timeout, output-limit, and filesystem-invariant enforcement with stable and discovery verdicts kept separate.
- Added bounded JSON, Markdown, and per-pass log reports with prior-run regression comparison and performance warnings.
- Added `--stable-only`, `--case`, `--only-failed`, and a refresh workflow that writes a candidate manifest and diff without mutating the stable corpus.
- Added offline unit and race coverage, live source attestation, documentation, Compose wiring, and executable wrappers.

[Full plan](../long/26-07-26-app-real-world-corpus-scan-harness.md)
