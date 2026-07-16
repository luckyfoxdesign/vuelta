# Harden Git process boundary

**Commits:**
- app `954d8ec` — "fix: harden git process boundary"

## What Changed

- Added a single `internal/gitexec` boundary that pins the root-owned absolute Git binary, uses a minimal explicit environment and isolates system/global Git configuration.
- Disabled repo-controlled hooks, fsmonitor, credential/SSH helpers, external diff, signing overrides, automatic maintenance and unsafe protocols; local upload/receive processes are hardened separately.
- Replaced filter-capable working-tree status/diff logic with literal Git blob hashing and object-only comparisons, so `.gitattributes` clean/smudge processes cannot execute.
- Made landing worktrees checkout-free, materialized them from bounded `git archive`, and replaced `git add` with a private-index `hash-object --no-filters`/`update-index` commit flow.
- Added strict remote, branch, tag, commit and transport validation plus a final NUL-delimited staged name/status recheck immediately before `commit-tree`.
- Migrated every production Git call site and added marker regressions for hooks, fsmonitor, external diff, clean filters, file-remote receive hooks, hostile environment and unsafe remotes.
- Verified the complete test suite, race detector and lint successfully.

[Full plan](../long/16-07-26-app-harden-git-process-boundary.md)
