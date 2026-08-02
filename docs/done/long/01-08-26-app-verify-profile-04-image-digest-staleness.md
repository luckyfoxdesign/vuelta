**Commits:**
- app `8a5fd80` — "feat: report stale verification image"

---
type: task
status: todo
project: app
created: 2026-08-01
area:
  - security
  - operator-experience
  - configuration
related_code:
  - app/internal/updater/updater_docker_image.go
  - app/internal/updater/snapshot.go
  - app/cmd/vuelta/scan.go
related_docs:
  - docs/ideas/app-verification-profile-autogeneration.md
source:
  kind: discussion
---

# Verify profile 04 — report a stale verification base image

**Status:** todo, not started
**Order:** 4 of 4. Follow-up; needs the pin produced by 01. Hygiene, not urgent.
**Last checked:** 2026-08-01

## Goal

Tell the operator when the digest pinned in `compose.verify.yml` has fallen
behind its upstream tag, so verification stops running in a silently ageing
environment.

## Context

`compose.verify.yml` pins the base runtime image by digest, which is required
by the Compose policy (`app/internal/testrunner/testrunner.go:493`). The pin is
correct at generation time and then frozen: `node:24-bookworm-slim` is
republished regularly, and months later the pinned digest can point at an image
carrying patched CVEs.

Nothing breaks when this happens — verification keeps passing, just in an older
environment. That is why this was split out of
`01-08-26-app-verify-profile-01-generate-hardened-compose.md`: it is hygiene, not a
failure mode, and folding it into the generator would roughly double that
task's scope.

The mechanism already exists. Docker-stack runtime images are resolved and
drift-checked through `ResolveDigestViaManifest`
(`app/internal/updater/snapshot.go:152`); the verification base image is the
same shape of problem.

## Implementation Steps

1. Extract the pinned image reference from the verification Compose service
   during `scan`, reusing the existing validated Compose model rather than
   re-parsing repository YAML.
2. Resolve the current tag digest through the existing registry egress path and
   compare. Keep it inside the network boundary `scan` already uses; add no new
   egress.
3. Report drift as a structured warning in text and JSON output. Do not fail
   `scan` and do not block `update`.
4. Never write the resolved digest back into the repository, matching the
   existing rule that a resolved image digest is never written into
   `.vuelta.yaml` (`app/cmd/vuelta/cli.go:62`).
5. Decide and document whether refreshing the pin is a flag on
   `project verify init` or a separate command, and make the warning name it.
6. Degrade quietly when the registry is unreachable: no drift claim, no
   failure.

## Definition Of Done

- [ ] `scan` reports when the verification base image digest differs from its
      upstream tag.
- [ ] The warning appears in both text and JSON output and never fails the
      scan.
- [ ] No repository file is modified by the check.
- [ ] An unreachable registry produces no false drift report and no failure.
- [ ] The warning names the exact command that refreshes the pin.
- [ ] `docker compose run --rm test`, `race`, `lint`, and `build` pass.

## Regression Tests

- Matching digest produces no warning.
- Differing digest produces exactly one structured warning per project.
- Registry failure produces neither warning nor error.
- The check writes nothing to the scanned repository.
- A project without a verification Compose file is skipped silently.

## Related

- Produces the pin this task monitors:
  `01-08-26-app-verify-profile-01-generate-hardened-compose.md`
- Existing digest drift precedent: `app/internal/updater/snapshot.go`
- Source idea: `docs/ideas/app-verification-profile-autogeneration.md`

[Short summary](../short/01-08-26-app-verify-profile-04-image-digest-staleness.md)
