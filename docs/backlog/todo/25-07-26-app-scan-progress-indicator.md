---
type: task
status: todo
project: app
created: 2026-07-25
area:
  - cli
  - ux
---

# Interactive Progress Indicator During Scan

**Status:** todo, not started
**Last checked:** 2026-07-25

## Goal

Replace the bare blinking cursor shown during long-running `scan` operations (e.g. Docker image pull/build for the scanner container) with visible progress feedback, so the user can tell the command is alive and roughly how far along it is.

## Context

Observed while running `vuelta scan -d <path> --verbose` interactively: after resolving the `--stack` prompt, the terminal shows nothing but an empty cursor for 20+ seconds (likely during scanner image pull/build) before any further output appears. No indication of progress or that the process hasn't hung.

Two rough phases:
- Indeterminate work (e.g. Docker pull/build) — no known step count, needs a spinner.
- Determinate work (e.g. "scanning N packages") — step count may be knowable in advance, could use a real progress bar.

Must respect existing terminal-awareness conventions already in the CLI (`--no-color`, `--no-input`, non-tty output for CI/log redirection) so piped/non-interactive output isn't polluted with spinner control characters.

## Implementation Steps

1. Identify the long-running stages in the scan pipeline that currently produce no output between start and next verbose log line.
2. Add an indeterminate spinner for stages without a known step count (guarded by tty detection and `--no-color`/`--no-input`).
3. Add a determinate progress bar for stages with a known step count, if any exist.
4. Ensure non-tty/CI output (piped, redirected, `--no-color`) stays clean (no control characters, no partial-line spinner frames).

## Definition Of Done

- [ ] Long-running scan stages show live progress feedback in an interactive terminal.
- [ ] Non-tty / `--no-color` output remains clean and unaffected.
- [ ] Behavior covered by a test or manually verified via `docker compose run --rm test`.

## Related

- Related tasks: ...
