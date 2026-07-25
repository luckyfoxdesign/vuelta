**Commits:**
- app `a8a1ceb` — "feat: extract ecosystem adapters and add deterministic stack resolution" (prior commit; already fixed this bug, no new app commit needed)

---
type: bug
status: todo
project: app
created: 2026-07-25
area:
  - cli
---

# Ambiguity Error Names A `--stack` Flag That `scan` Rejects

**Status:** todo, not started
**Last checked:** 2026-07-25

## Goal

`vuelta scan` should accept whatever flag its own error message tells the user to pass, so ambiguous-stack onboarding can be resolved non-interactively.

## Context

Running `vuelta scan -d <path>` against a project with both `docker` and `python` signals:

```
$ vuelta scan -d /path/to/project
--stack is required; detected options: docker, python
--stack: vuelta: project detection is ambiguous: read --stack: EOF
```

Passing the flag the error names fails immediately:

```
$ vuelta scan -d /path/to/project --stack python --no-input --verbose --json
{"...","errors":[{"code":"invalid_invocation","message":"unknown option \"--stack\" for scan\n..."}]}
```

`vuelta help scan` does not list `--stack` among its options either, confirming it is not a real flag on this command. The only way found to resolve the ambiguity was answering an interactive prompt in a real terminal (which then persists the choice to the target project's `.vuelta.yaml`).

## Repro Steps

1. Have a project directory with signals for two+ stacks (e.g. a `Dockerfile` and a `requirements.txt`).
2. Run `vuelta scan -d <path>` (first-time onboarding, no `.vuelta.yaml` yet).
3. Observe the ambiguity error naming `--stack`.
4. Run `vuelta scan -d <path> --stack <value>`.
5. Observe `unknown option "--stack" for scan`.

## Expected

Either:
- `scan` accepts `--stack <value>` to resolve first-run ambiguity non-interactively, or
- the error message names whatever mechanism actually works (e.g. `project add --stack` or a `.vuelta.yaml` field to pre-seed), not a flag `scan` rejects.

## Actual

The error message and the command's own `--help` disagree about whether `--stack` exists on `scan`.

## Definition Of Done

- [x] `scan`'s ambiguity error names a mechanism that actually works non-interactively.
- [x] Non-interactive first-run onboarding of an ambiguous-stack project succeeds without manual `.vuelta.yaml` pre-seeding.
- [x] Covered by a test or manually verified via `docker compose run --rm test`.

## Related

- Task: `docs/backlog/todo/25-07-26-app-stack-resolution-ux.md`

## Implementation Notes

This bug was already fixed as a side effect of the companion task `25-07-26-app-stack-resolution-ux` (`docs/done/long/25-07-26-app-stack-resolution-ux.md`, commit `a8a1ceb`), which added `--stack` to `scan` (`cmd/vuelta/cli.go`, `cmd/vuelta/scan.go`) and rewrote the ambiguity error (`ambiguousStackError` in `cmd/vuelta/scan_config.go`) to name the exact working command instead of a rejected flag. No new app commit was needed; this task closes as verified, not as new work.

Verification performed while starting this task (current app HEAD `ec4ca14`):
- Unit tests already cover the exact scenario: `docker compose run --rm test go test ./cmd/vuelta/... -run Stack -v` — `TestSelectScanConfigurationStackFlagResolvesAmbiguity` and `TestSelectScanConfigurationAmbiguousStackNamesWorkingFix` pass.
- `vuelta help scan` now lists `--stack STACK`.
- Live repro against a throwaway Docker+Python fixture inside the test container:
  - `vuelta scan -d <path> --no-input` → `--stack is required: detected: docker, python` plus `Resolve non-interactively: vuelta scan --directory <path> --stack <value>`.
  - `vuelta scan -d <path> --stack python --no-input --verbose --json` → flag is accepted (no `unknown option` error), ambiguity resolved, `.vuelta.yaml` onboarded with `workspace.stack: python`. The only failure past that point was the expected `docker.developer is required; run vuelta environment bootstrap` (no Docker daemon trust configured in this sandbox), unrelated to this bug.
- `docker compose run --rm lint` — 0 issues.

[Short summary](../short/25-07-26-app-stack-flag-missing.md)
