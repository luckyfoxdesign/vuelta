---
type: done_short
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

# Interactive Progress Indicator During Scan

**Commits:**
- app `ec4ca14` — "feat: show a spinner for long-running scan stages"

## What Changed

- Added `cmd/vuelta/spinner.go`: `scanProgress`, an indeterminate spinner gated on stderr-is-TTY + `!noColor` + `!jsonOutput` + `NO_COLOR` unset + `TERM != dumb`; falls back to today's plain single-line message otherwise, so non-tty/CI/`--no-color`/`--json` output is unchanged.
- Threaded `--no-color` into `scan` the same way `--no-input` already was (new `--internal-no-color` passthrough, `scanOptions.noColor`).
- Wired the spinner into the four previously-silent scan stages (toolchain image pull/build, vulnerability scan, GitHub alerts, package scan) in `scan.go`, replacing the one-shot "Preparing scanner..." print that used to precede a long silent gap.
- No determinate progress bar: confirmed no stage exposes a known step count (Docker exec output is fully buffered, not streamed), so that part of the original idea doesn't apply yet.

Verified with `docker compose run --rm lint`, `test`, and `race` (all clean). The animated spinner itself wasn't visually confirmed in a real terminal — worth a manual `vuelta scan` run against an uncached toolchain image.

---
[Full plan](../long/25-07-26-app-scan-progress-indicator.md)
