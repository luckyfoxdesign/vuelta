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

- [ ] `scan`'s ambiguity error names a mechanism that actually works non-interactively.
- [ ] Non-interactive first-run onboarding of an ambiguous-stack project succeeds without manual `.vuelta.yaml` pre-seeding.
- [ ] Covered by a test or manually verified via `docker compose run --rm test`.

## Related

- Task: `docs/backlog/todo/25-07-26-app-stack-resolution-ux.md`
