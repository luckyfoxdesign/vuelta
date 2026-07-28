---
type: done_short
status: done
project: app
created: 2026-07-28
area:
  - acceptance
  - cli
  - reliability
---

# Add A Configurable Corpus Case Timeout

**Commits:**
- app `9bf266a` — "feat: add configurable corpus timeout"

## What Changed

- Added a local-only `vuelta-corpus scan --timeout DURATION` override while
  retaining the five-minute default and enforcing a 24-hour maximum.
- Applied the effective timeout separately to every selected corpus pass and
  preserved sequential continuation after a timeout.
- Recorded the effective duration in JSON and Markdown reports and retained
  non-default values in reproduction commands.
- Added parsing, scanner, classification, report and cleanup coverage; full
  test, race and lint suites pass.

---
[Full plan](../long/28-07-26-app-corpus-configurable-case-timeout.md)
