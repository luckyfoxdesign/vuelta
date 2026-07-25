**Commits:**
- app `7491e74` — "fix: stop mislabeling scan config-validation failures as ambiguous detection"

---
type: bug
status: todo
project: app
created: 2026-07-26
area:
  - cli
  - ux
  - dx
related_code:
  - app/cmd/vuelta/scan_config.go
  - app/internal/configinit/init.go
  - app/internal/config/config.go
source:
  kind: observation
---

# Missing Runtime Image Digest Is Reported As Ambiguous Detection

**Status:** todo, not started
**Last checked:** 2026-07-26

## Goal

A docker-stack onboarding that fails because no digest-pinned runtime image was found should say exactly that, name the offending file and line, and offer a fix that `scan` can actually perform — instead of blaming stack detection.

## Context

Observed while scanning an Astro landing project (`Dockerfile` with `FROM node:20-alpine`, `compose.yml` where every service uses `build: .`):

```
$ vuelta scan -d /path/to/landing
vuelta: project detection is ambiguous: generated workspace is invalid: workspaces[0].docker_images.runtime_images: required to scan the immutable production runtime image
```

Three separate defects compound into this one message:

1. **Wrong attribution.** `ambiguousStackError` (`cmd/vuelta/scan_config.go:213`) is a catch-all: every error that is not a `--stack` `MissingValueError` gets the `project detection is ambiguous` prefix. Detection was not ambiguous at this point — a stack was already resolved to `docker` and `BuildWorkspace` failed at `cfg.Validate()` (`internal/configinit/init.go:450`). The message sends the reader to investigate detection while the real cause is `Dockerfile:1`.

2. **A dead-end option is offered.** `Detect` appends `docker` to the stack list whenever a project-root Dockerfile exists (`internal/configinit/init.go:124`), so this project resolves to `[docker, node]` and prompts. But the `docker` branch can never succeed here: `dockerRuntimeImages` only keeps `FROM` references containing `@sha256:` (`internal/configinit/init.go:159-163`) and `composeRuntimeImages` only keeps explicit `image:` values (`internal/configinit/init.go:186-205`), so `d.RuntimeImages` is empty, and validation rejects the docker stack unconditionally (`internal/config/config.go:805`). `Detect` already holds the data needed to know this before offering the choice.

3. **No non-interactive escape.** `--runtime-image` exists only on `project add` (`cmd/vuelta/cli.go:105`, `cmd/vuelta/project.go:182`). `scan` does not expose it (`cmd/vuelta/scan.go:286-300`), so there is no flag-based way to resolve this during first-run onboarding. This is the same class as the already-recorded `25-07-26-app-stack-flag-missing.md`: the failure implies a fix the command cannot perform.

## Repro Steps

1. Take a project with a project-root `Dockerfile` whose base image is tag-pinned, not digest-pinned (e.g. `FROM node:20-alpine`), and a `compose.yml` whose services all use `build: .` with no `image:` key.
2. Run `vuelta scan -d <path>` with no existing `.vuelta.yaml`.
3. Resolve the stack prompt to `docker` (or pass `--stack docker`).
4. Observe the error above.

## Expected

- The error names the real cause and location, e.g. `Dockerfile:1: FROM node:20-alpine is tag-pinned; image CVE scanning requires image@sha256:...`.
- `docker` is not offered as a stack option when detection already knows no digest-pinned runtime image exists.
- The message names a mechanism that works, and that mechanism exists on `scan`.

## Actual

The config-validation failure is relabeled as ambiguous detection, the reader is pointed at the wrong subsystem, and the only stack option that detection offered alongside `node` was one that could not succeed.

## Definition Of Done

- [x] `ambiguousStackError` no longer prefixes non-ambiguity errors; validation failures surface under their own wording.
- [ ] The runtime-image failure names the file, the offending reference, and why it does not qualify.
- [ ] `Detect` does not offer `docker` as a stack option in a state where it cannot succeed (or the prompt marks it unavailable with the reason).
- [ ] The suggested fix is executable via a flag `scan` accepts, or the message names the config field to edit instead.
- [x] Covered by a test or manually verified via `docker compose run --rm test`.

## Sequencing

Defect 1 (wrong attribution) is independent and can land immediately. Defects 2 and 3 are only worth a narrow fix if the companion task is not being taken on soon: once digests are resolved at scan time, `docker` becomes a viable stack for tag-pinned projects, so any logic that hides the option or adds `--runtime-image` to `scan` would be reversed. Prefer fixing 1 here and letting the task subsume 2 and 3.

## Related

- Task: `docs/backlog/todo/26-07-26-app-image-scan-digest-resolution.md` — removes the hard requirement this bug reports on, by resolving digests at scan time instead of demanding them in config.
- Prior bug of the same class: `docs/backlog/bugs/25-07-26-app-stack-flag-missing.md`
- Task: `docs/done/long/25-07-26-app-stack-resolution-ux.md`

## Implementation Notes

Per the task's own Sequencing note, only Defect 1 was fixed here; Defects 2 and 3 are deliberately left to `docs/backlog/todo/26-07-26-app-image-scan-digest-resolution.md`, which resolves digests at scan time and would otherwise force this fix to be reversed.

`ambiguousStackError` (`cmd/vuelta/scan_config.go`) previously wrapped any non-`--stack` error with a hardcoded `errors.As` check that fell through to `project detection is ambiguous: %w` for everything that wasn't a `*configinit.MissingValueError{Flag: "--stack"}`. It now returns early with the error unwrapped whenever it is not a `*configinit.MissingValueError` at all, so a `cfg.Validate()` failure (e.g. the missing-runtime-digest case in this bug) surfaces as `generated workspace is invalid: workspaces[0].docker_images.runtime_images: required to scan the immutable production runtime image` instead of being misattributed to ambiguous detection. Other `MissingValueError` flags (e.g. `--package-manager`) keep the existing "ambiguous" wording, since those genuinely are unresolved choices.

Added `TestSelectScanConfigurationMissingRuntimeDigestSurfacesValidationNotAmbiguity` (`cmd/vuelta/scan_config_test.go`), reproducing the bug's exact repro (tag-pinned `Dockerfile`, `compose.yml` with `build: .` only, single unambiguous `docker` stack) and asserting the surfaced error names `docker_images.runtime_images` and does not contain "ambiguous".

Verified: `docker compose run --rm test` (all packages pass) and `docker compose run --rm lint` (0 issues).

[Short summary](../short/26-07-26-app-runtime-image-error-misattributed.md)
