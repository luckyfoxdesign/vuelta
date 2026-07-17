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
  - security
related_code:
  - app/internal/toolchain
  - app/internal/config
  - app/cmd/vuelta
  - app/scanner-images
related_docs:
  - docs/backlog/todo/17-07-26-app-toolchain-profile-suggest-command.md
  - docs/backlog/todo/17-07-26-app-toolchain-capability-profiles.md
  - docs/backlog/todo/17-07-26-app-self-contained-package-scanner-images.md
source:
  kind: discussion
---

# Add `vuelta toolchain build`: semi-automate building and registering a new profile

**Status:** todo, not started — needs an explicit trust-boundary decision before
implementation (see Open Decision below)

## Goal

Extend `17-07-26-app-toolchain-profile-suggest-command.md`'s generated recipe
from "copy this command and run it yourself" to "run one Vuelta command and
the profile is built, pushed, and ready to paste into config" — for an
operator who already has registry write access configured. This is about
reducing operator effort further, not about making scans themselves adaptive:
the resulting profile is still explicit, pinned, and reviewed before it's
added to `update.toolchain_profiles`.

## Context

Building the six scanner-image profiles locally (2026-07-17, see
`docs/wip/17-07-26-app-real-engine-scan-acceptance-matrix.md`) took real,
repeated `docker buildx build --platform ... --push` invocations per profile,
each needing a resolved base-image digest and an exact tool version. That
work is mechanical once `vuelta toolchain suggest` (the prerequisite task)
already knows the Dockerfile and build-args — the only missing piece is
actually invoking `docker buildx build --push` and reading back the resulting
digest, then writing it into the operator's config.

## Open Decision (resolve before implementing)

Vuelta's `scan`/`update` paths are deliberately positioned as read-only /
sandboxed, and never hold registry *write* credentials or invoke
`docker buildx ... --push` today. Adding a command that builds and pushes
images is a real expansion of what Vuelta touches, even if it's operator-only
and separate from the scan/update binaries' trust boundary. Before building
this:

- Decide whether this lives in the main `vuelta` binary (gated behind a
  subcommand never reachable from `scan`/`update`) or a genuinely separate
  operator-only tool/script, to keep the scanning binary's own attack surface
  unchanged.
- Decide how registry credentials are supplied (existing `docker login`
  session vs. an explicit credential flag/env var) — do not read ambient
  Docker config implicitly, consistent with how the rest of the codebase
  treats Docker/registry auth (see `16-07-26-app-docker-context-identity.md`
  and `16-07-26-app-migrate-docker-backend-to-sdk.md`).
- Decide whether the command may also *write* the resulting profile into the
  operator's config automatically, or must only print it for manual review —
  given a profile becomes part of the trusted catalog that snapshots pin to,
  an explicit human review step before it takes effect is probably right.

## Implementation Steps

1. Resolve the Open Decision above and record it here or in an architecture
   note before writing code.
2. Reuse `vuelta toolchain suggest`'s Dockerfile/build-arg resolution (from
   the prerequisite task) instead of duplicating it.
3. Add the build/push step (`docker buildx build --platform ... --push`),
   surfacing real build/push failures directly — this command is
   operator-facing and diagnostic, unlike scan/update's redacted errors.
4. Resolve the exact `@sha256:` digest of the pushed image and render the
   complete `update.toolchain_profiles` YAML entry, matching the shape
   `vuelta toolchain suggest` already prints.
5. Per the Open Decision, either print this for the operator to paste in, or
   append it to config with a clear diff/confirmation step — never silently.
6. Add this profile-build flow as a documented, reviewed step before a new
   profile is added to the real-engine acceptance matrix
   (`17-07-26-app-real-engine-scan-acceptance-matrix.md`), so a newly built
   profile is proven against a real scan before operators rely on it.

## Definition Of Done

- [ ] Trust-boundary decision above is made and documented.
- [ ] One command takes a project path (or explicit stack/package-manager/
  version) and a registry destination, and produces a pushed, digest-pinned
  image plus the exact config snippet to add.
- [ ] No implicit registry credential discovery; failure to authenticate is
  an explicit, actionable error.
- [ ] The command's own attack surface (build/push, registry credentials)
  is isolated from the `scan`/`update` code paths' trust boundary.
- [ ] Documented in `docs/runbook-local.md` as the recommended path for
  onboarding a new toolchain profile, alongside (or replacing) the fully
  manual `scanner-images/README.md` walkthrough.

## Related

- Prerequisite: `17-07-26-app-toolchain-profile-suggest-command.md`
- Profile resolver: `17-07-26-app-toolchain-capability-profiles.md`
- Scanner image recipes: `17-07-26-app-self-contained-package-scanner-images.md`
- Docker/registry trust boundary precedent:
  `security/16-07-26-app-docker-context-identity.md`,
  `16-07-26-app-migrate-docker-backend-to-sdk.md`
