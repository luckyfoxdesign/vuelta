---
type: task
status: todo
project: app
created: 2026-07-17
area:
  - cli
  - configuration
  - compatibility
  - scanning
related_code:
  - app/internal/toolchain
  - app/internal/config
  - app/cmd/vuelta
  - app/scanner-images
related_docs:
  - docs/backlog/todo/17-07-26-app-toolchain-capability-profiles.md
  - docs/backlog/todo/17-07-26-app-self-contained-package-scanner-images.md
  - docs/backlog/todo/17-07-26-app-toolchain-profile-build-command.md
  - docs/wip/17-07-26-app-real-engine-scan-acceptance-matrix.md
source:
  kind: discussion
---

# Add `vuelta toolchain suggest`: turn an unsupported project into a copy-pasteable build recipe

**Status:** todo, not started

## Goal

When `vuelta scan`/`project add` hits a project whose runtime, package manager,
lock format, or platform has no matching entry in `update.toolchain_profiles`,
the operator currently has to manually: read the right Dockerfile under
`app/scanner-images/`, work out which `--build-arg`s it needs, pick tool
versions, and hand-assemble the `docker buildx build` command and the YAML
profile block. This task replaces that manual lookup with a generated,
ready-to-run recipe, so the only local, no-registry, no-credentials part of
onboarding a new stack is fully automatic.

This does not make Vuelta "adaptive" (it still never builds or downloads
anything unpinned at scan time — see the discussion in
`17-07-26-app-toolchain-capability-profiles.md`). It only removes the manual
translation step between "here's what's unsupported" and "here's the exact
command to fix that", for the person operating Vuelta, not the end user
running `scan`.

## Context

Project constraint detection is already fully automatic:
`internal/toolchain.Detect` reads `package.json`/`pyproject.toml` plus the
selected lock file and produces a `Constraints{Stack, PackageManager, Runtime,
PackageManagerVersion, LockFormat, Platform}` value with no user input.
`internal/toolchain.Resolve` already turns a failed match into an actionable
error naming exactly what's missing (see `internal/toolchain/toolchain.go`,
the `"no compatible toolchain %s for runtime=%q manager=%s@%q lock=%s
platform=%s"` error). What's missing is the next step: mapping that same
`Constraints` value to (a) which `scanner-images/*.Dockerfile` implements it,
and (b) a filled-in build command, instead of leaving the operator to work
that out from `scanner-images/README.md` by hand.

Found empirically while building and testing all six scanner-image profiles
locally (2026-07-17): the manual recipe is small per profile (one
`docker buildx build --build-arg ... --tag ... --push .` line, following
`scanner-images/README.md`), but requires knowing exact base-image tags/
digests and current tool versions, which is exactly the kind of detail an
operator has to look up externally each time. Generating it removes that
lookup.

## Implementation Steps

1. Add a `Stack + PackageManager → Dockerfile path + required build args` table
   (npm → `node-ncu.Dockerfile`, pnpm → `node-pnpm.Dockerfile`, bun →
   `bun-ncu.Dockerfile`, poetry → `python-poetry.Dockerfile`, uv →
   `python-uv.Dockerfile`, pip-tools → `python-pip-tools.Dockerfile`), reusing
   the six profiles that already have real, verified Dockerfiles.
2. Add `vuelta toolchain suggest --project PATH [--stack X --package-manager Y]`
   (or wire the same output into the existing `scan`/`project add` failure
   path when the error is specifically "no compatible toolchain profile").
   Input is the same allowlisted manifest/lock read `Detect` already does; no
   new file access.
3. Print: the detected `Constraints`, the matching Dockerfile path, and a
   complete `docker buildx build --platform ... --build-arg ... --tag
   <registry>/<name>:<version>-<arch> --push .` command with every build-arg
   filled in from the detected constraints. Decide and document how the tool
   *version* to pin gets chosen — e.g. require the operator to pass
   `--tool-version`, or look it up read-only against the registry (npm/PyPI)
   at suggest time; do not silently pick "latest" without saying so, since
   that value ends up pinned into a security-relevant profile.
4. Also print the exact `update.toolchain_profiles` YAML entry to paste into
   config once the operator has a real digest (mirroring the shape already
   used in `config.example.yaml`'s commented example), with `image:` left as
   an explicit placeholder for the digest.
5. This command must not touch Docker, a registry, or credentials — it is
   pure local read + template rendering. Keep this constraint literal (it's
   the reason this is a separate, lower-risk task from
   `17-07-26-app-toolchain-profile-build-command.md`, which does perform the
   build/push).
6. Document the command in `docs/runbook-local.md` and
   `app/scanner-images/README.md`, replacing the current fully-manual
   walkthrough with "or run `vuelta toolchain suggest`".

## Definition Of Done

- [ ] Given an unsupported project, the operator gets a build command and
  config snippet without opening any `scanner-images/*.Dockerfile` by hand.
- [ ] The printed build-arg values match `Detect`'s constraints exactly for
  all six supported stack/package-manager combinations.
- [ ] Running the printed command as-is produces a working image (verified
  manually for each of the six profiles, matching the compatibility already
  proven in the real-engine acceptance matrix).
- [ ] The command performs no Docker build/push and needs no registry
  credentials.
- [ ] `docs/runbook-local.md` and `scanner-images/README.md` reference the
  command instead of (or alongside) the manual recipe.

## Related

- Profile resolver this builds on: `17-07-26-app-toolchain-capability-profiles.md`
- Scanner image recipes: `17-07-26-app-self-contained-package-scanner-images.md`
- Follow-up automation: `17-07-26-app-toolchain-profile-build-command.md`
