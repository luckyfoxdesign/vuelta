---
type: done_short
status: done
project: app
created: 2026-07-16
---

# Fix Changed Path Allowlist Semantics

**Commits:**
- app `367ba33` — "fix: harden changed path allowlist"

## What Changed

- Replaced basename fallback with validated, platform-independent Git repository-relative slash-path matching.
- Added NUL-delimited status handling and fail-closed checks for unsafe paths, statuses, modes, and file types.
- Made commits from a private staged index and an immutable, policy-checked tree to close the final staging/commit race.
- Added regressions for root versus nested paths, explicit globs, unsafe patterns, post-check mutation, and unusual Git filenames.

---
[Full plan](../long/16-07-26-app-fix-changed-path-allowlist.md)
