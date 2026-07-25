---
type: task
status: done
project: app
created: 2026-07-25
area:
  - cli
  - ux
related_code:
  - app/cmd/vuelta/cli.go
  - app/cmd/vuelta/scan.go
  - app/cmd/vuelta/scan_test.go
  - app/cmd/vuelta/spinner.go
  - app/cmd/vuelta/spinner_test.go
---

**Commits:**
- app `ec4ca14` — "feat: show a spinner for long-running scan stages"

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

- [x] Long-running scan stages show live progress feedback in an interactive terminal.
- [x] Non-tty / `--no-color` output remains clean and unaffected.
- [x] Behavior covered by a test or manually verified via `docker compose run --rm test`.

## Related

- Related tasks: ...

## Investigation Notes

- The reported gap traces to `internal/toolchain.Prepare`: it fires one `announce` message right before `docker build` runs, then nothing until the build (fully buffered via `internal/dockerexec`, never streamed) returns. Three other scan stages (vulnerability scan, GitHub alerts, package scan) have the same silent-until-done shape.
- No stage exposes a known step count (Docker CLI exec output is fully buffered, not streamed as JSON progress events), so only the indeterminate spinner was implemented; a determinate progress bar is not applicable yet.
- `cmd/vuelta/cli.go` already had TTY/`NO_COLOR`/`TERM=dumb` detection (`terminalOutput`) but it was never wired into `scan.go`, which is a standalone function using raw `os.Stderr`. `--no-color` also wasn't threaded into scan at all — only `--no-input` was.

## What Changed

- Threaded `--no-color` into scan the same way `--no-input` already is: `cli.go` dispatch adds an internal `--internal-no-color` flag when `globals.noColor` is set; `parseScanOptions` reads it into a new `scanOptions.noColor` field.
- Added `cmd/vuelta/spinner.go`: `scanProgress`, a ticker-driven indeterminate spinner (`\r`-redrawn, cleared on stop) gated by `scanProgressEligible()` — stderr is a TTY, `!noColor`, `!jsonOutput`, `NO_COLOR` unset, `TERM != dumb`. When not eligible it falls back to the exact plain single-line message scan already produced, so non-tty/CI/`--no-color`/`--json` output is unchanged.
- Wired the spinner into the four previously-silent stages in `scan.go` (`scanOneTarget`/`scanOneTargetWith`): toolchain prepare (replacing the one-shot `announce` print), vulnerability scan, GitHub alerts, package scan. Each starts before its call and stops right after, on both success and failure paths.
- Added `spinner_test.go` (eligibility logic, animated start/stop is bounded and clears its line, non-animated fallback prints one plain line) and a `scan_test.go` case proving non-tty output contains the plain phase lines with no `\r`/ANSI control characters.
- Verified with `docker compose run --rm lint`, `test`, and `race` (all clean). The animated spinner itself could not be visually confirmed in this sandbox, since command execution here isn't attached to a real TTY (`scanProgressEligible` always evaluates false); worth a quick manual `vuelta scan` run in an interactive terminal, ideally against an uncached toolchain image.

---
[Short summary](../short/25-07-26-app-scan-progress-indicator.md)
