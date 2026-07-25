**Commits:**
- app `a8a1ceb` — "feat: extract ecosystem adapters and add deterministic stack resolution"

---
type: task
status: todo
project: app
created: 2026-07-25
area:
  - cli
  - ux
  - dx
---

# Deterministic Stack Resolution For Human And Automation

**Status:** todo, not started
**Last checked:** 2026-07-25

## Goal

Define one resolution order for ambiguous stack detection (e.g. a project with both `docker` and `python` signals) that works without friction for an interactive human and without hanging or silently drifting for automation (CI, scheduled scans, `--no-input`).

## Context

Observed while scanning a project with both Docker and Python signals (`vuelta scan -d <path>`): the CLI printed `--stack is required; detected options: docker, python` and appeared to want an answer, but there is no working non-interactive way to supply it (see the companion bug: `docs/backlog/bugs/25-07-26-app-stack-flag-missing.md`). The choice, once made, is persisted to the target project's `.vuelta.yaml` (`workspace.stack`), so it is not re-asked on subsequent runs — but nothing detects if the persisted value later disagrees with what onboarding would now detect (e.g. a `pyproject.toml` gets added to a project onboarded as `docker`).

Three pulls in tension:
- Human (interactive terminal): wants minimal friction, asked once, remembered after.
- Automation (CI, `--no-input`, scheduled `scan --all --json`): must never block on stdin; needs a deterministic outcome or a clear non-zero exit, never a silent guess.
- Long-lived config: the persisted stack can go stale as a project's toolchain evolves; using it silently forever risks scanning the wrong manifest.

## Implementation Steps

1. Define and document the resolution order: explicit `--stack` flag > persisted `.vuelta.yaml` value > interactive prompt (only when stdin is a tty and `--no-input` is not set) > fail fast with an actionable error.
2. On fail-fast (non-interactive, ambiguous, no flag, no persisted value), the error must name the exact next step (flag to pass, or config field to edit) — not just list detected options.
3. Add drift detection: on each scan, compare freshly detected stack signals against the persisted `workspace.stack`. If they disagree, warn in interactive mode; fail closed (non-zero exit, no silent scan) under `--no-input`/CI.
4. Decide and document how to force re-resolution deliberately (e.g. re-running with an explicit `--stack` flag updates the persisted config; editing `.vuelta.yaml` by hand is also valid and should be recognized on the next run).

## Definition Of Done

- [x] Resolution order is implemented and documented (flag > persisted config > interactive prompt > fail fast).
- [x] Non-interactive ambiguous runs (`--no-input`, no flag, no persisted value) fail with a message naming the exact fix, never hang.
- [x] Drift between persisted `workspace.stack` and freshly detected signals is surfaced (warning interactively, hard failure under `--no-input`).
- [x] Covered by a test or manually verified via `docker compose run --rm test`.

## Related

- Bug: `docs/backlog/bugs/25-07-26-app-stack-flag-missing.md`
- Related tasks: `docs/backlog/todo/25-07-26-app-scan-progress-indicator.md`, `docs/backlog/todo/25-07-26-app-verbose-output-structure.md`

## Implementation Notes

- Added `--stack` to `scan` (`cmd/vuelta/scan.go`, `cli.go`), threaded through `resolveAmbiguousWorkspace`/`BuildWorkspace` so it resolves first-run ambiguity, closing the companion bug where the old error named a flag `scan` rejected.
- `ambiguousStackError` (`cmd/vuelta/scan_config.go`) wraps a `--stack` `MissingValueError` with the exact non-interactive command to run, instead of only listing detected options.
- An explicit `--stack` that disagrees with an already-persisted `workspace.stack` fails fast naming both fixes (remove `.vuelta.yaml` and re-run, or hand-edit `workspace.stack`) rather than silently ignoring the flag or auto-rewriting a workspace whose package manager/allowed paths/verification profile/docker images all depend on the stack.
- `detectStackDrift` re-runs `configinit.Detect` on every scan of an already-onboarded project and compares it to the persisted stack: interactive sessions get a non-fatal warning (`scanConfigSelection.DriftWarning`, surfaced through the normal scan warnings); `--no-input`/`--json`/non-tty fail closed.
- Decision and resolution order documented in `docs/product/architecture/stack-resolution.md`; `PROJECT_MAP.md` cross-references it from Known Sharp Edges.
- Discovered along the way (documented, not fixed here — out of scope, needs a new dependency and touches every call site): `configinit.IsTerminal` classifies `/dev/null` as an interactive terminal because it only checks `os.ModeCharDevice`, so an unattended job with stdin redirected to `/dev/null` without an explicit `--no-input` is misclassified as interactive (no hang, but the wrong error shape).
- This commit was bundled together with an already in-progress, unrelated ecosystem-adapter extraction refactor (`docs/wip/24-07-26-app-extract-ecosystem-adapters.md`) that was left uncommitted in the working tree; per explicit user decision, both landed in one commit rather than being split.

[Short summary](../short/25-07-26-app-stack-resolution-ux.md)
