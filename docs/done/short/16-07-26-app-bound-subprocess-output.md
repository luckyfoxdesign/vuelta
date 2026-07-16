# Bound subprocess output

**Commits:**
- app `f2b140a` — "fix: bound subprocess output"

## What Changed

- Added concurrent-safe bounded output collectors: `Tail` retains a marked diagnostic tail, while `Limit` caps structured output and cancels the child on overflow.
- Applied soft tails to local package updates, test runs, updater diagnostics, scanner stderr, and the tracked-policy Git check; raw logs remain out of notifications.
- Applied fail-closed hard caps to scheduler JSON, read-only update discovery, and vulnerability scanner reports, with `WaitDelay` protection after cancellation.
- Added deterministic cap, concurrency, cancellation, and normal-output regression tests. Docker lint and the full test suite pass.

[Full plan](../long/16-07-26-app-bound-subprocess-output.md)
