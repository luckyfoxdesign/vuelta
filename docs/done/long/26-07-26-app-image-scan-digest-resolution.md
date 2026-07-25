**Commits:**
- app `7b671fc` — "feat: resolve image digests at scan time instead of requiring them in config"

---
type: task
status: todo
project: app
created: 2026-07-26
area:
  - cli
  - scanning
  - ux
  - dx
related_code:
  - app/internal/vulnscan/vulnscan.go
  - app/internal/config/config.go
  - app/internal/configinit/init.go
  - app/internal/projectstate/state.go
  - app/cmd/vuelta/scan.go
source:
  kind: discussion
---

# Resolve Image Digests At Scan Time Instead Of Asking The User For Them

**Status:** todo, not started
**Last checked:** 2026-07-26

## Goal

A human should never hand-paste a `sha256:` digest into project config. Config records the *intent* (`node:20-alpine`); the scanner resolves it to an exact digest at scan time through the existing egress path, records what it actually scanned in the scan result, and only skips — loudly — when nothing is resolvable.

## Context

Today `runtime_images` is a hard schema requirement for the docker stack (`internal/config/config.go:805`) and only digest-pinned references are ever detected (`internal/configinit/init.go:159-163`, `186-205`). The modal repository — `FROM node:20-alpine` plus compose services using `build: .` — therefore cannot be onboarded as docker at all. Observed failure: `docs/backlog/bugs/26-07-26-app-runtime-image-error-misattributed.md`.

Two facts about the current implementation set the direction:

- **Registry access already exists and is already controlled.** `scanImages` invokes trivy with `--image-src registry` and passes `cfg.Update.Egress` (`internal/vulnscan/vulnscan.go:268-269`). Image scanning is *already* a network operation against a registry through the egress proxy. Resolving a tag to a digest is the same call, to the same registry, over the same path — it introduces no new trust boundary.
- **The scan is scoped to OS packages.** trivy runs with `--pkg-types os` (`internal/vulnscan/vulnscan.go:263`). The OS package surface of a derived image is the base image's surface plus whatever `apk add`/`apt-get install` the Dockerfile adds. For a Dockerfile that installs no OS packages, scanning the resolved base image is a near-exact answer for the built artifact, not a weak substitute.

The design decision is therefore **not** whether to resolve digests, but *where the resolved digest lives*. Writing it back into `.vuelta.yaml` at onboarding creates a silently frozen pin: months later the tool scans a stale image while the project believes it is covered. That is fail-open in slow motion, which `docs/done/short/19-07-26-app-phase1-1-scan-failopen-audit.md` established as unacceptable here.

Split intent from resolution, mirroring the manifest/lockfile separation this tool already reasons about for dependencies:

- `.vuelta.yaml` holds the human-readable, git-diffable intent (a tag, or an explicit digest if the project genuinely pins one).
- Resolution happens per scan, and the resolved digest is recorded in the scan result (`internal/projectstate`, `.vuelta/last-scan.md` and snapshots) — an audit record, in the place audit records belong.

This also turns base-image drift into a reportable event: the previous scan resolved to X, this one resolves to Y. With a hand-pasted pin that signal is unobtainable.

## Resolution Ladder

Replaces today's binary works/does-not-work outcome:

1. **Exact digest in config** — scan it as-is. Current behavior, unchanged.
2. **Explicit `image:` tag in compose** — resolve, scan. This is the artifact actually deployed; the strongest claim the tool can make.
3. **`FROM <tag>` with `build: .`** — resolve and scan the base image, explicitly labelled as a base-image proxy for the built artifact.
4. **Nothing resolvable** (`FROM scratch`, unreachable private registry, no image reference at all) — skip the image stage loudly, per the capability rules below.

## Honesty Requirement

For tier 3 the tool scans the base image, *not* the project's built artifact. Output must state this plainly. False assurance is a worse outcome than a visible skip, and it is the main risk this task introduces.

The Dockerfile is already in the validated scan bundle, so `RUN` lines invoking `apk add` / `apt-get install` / `yum install` are statically detectable. When present, the proxy is weaker — the tool must downgrade its wording accordingly rather than claiming base-image coverage represents the artifact.

## Implementation Steps

1. Relax `validateWorkspace` (`internal/config/config.go:805`) so `docker_images.runtime_images` is not a validation-time requirement for the docker stack; keep `docker_images.files`, and keep rejecting a malformed value that *is* present.
2. Widen detection (`internal/configinit/init.go:159-163`, `186-205`) to record tag references as intent, not only digest-pinned ones, so onboarding produces a usable workspace for tiers 2 and 3.
3. Add a digest resolver that runs inside the existing scan container with `cfg.Update.Egress`, resolving a tag to an exact digest per platform from `imagePlatforms`. Reuse the trivy/registry path already wired up rather than introducing a new client or a host-side `docker` call.
4. Rework `imageDigests` (`internal/vulnscan/vulnscan.go:302-333`) so a non-digest reference triggers resolution instead of returning an error; a reference that cannot be resolved yields the tier-4 skip, not a hard failure.
5. Record per-scan what was scanned: intent reference, resolved digest, platform, resolution timestamp, and tier — in `internal/projectstate` and in the JSON envelope.
6. Report base-image drift: when a tier-2/3 intent resolves to a different digest than the previous scan of the same project, surface it as a distinct signal.
7. Implement the tier-4 skip as a structured capability outcome (modelled on the existing `UnsupportedReason` / `VerificationScanOnly` vocabulary at `internal/config/config.go:790-793`) — visible in human output with the reason, structured in the JSON envelope, never a bare warning string.
8. Add `--require-image-scan` so CI can turn a tier-4 skip into a non-zero exit; document it in `cmd/vuelta/cli.go`.
9. Document the ladder, the intent/resolution split, and the tier-3 honesty rule in `docs/product/architecture/`.

## Definition Of Done

- [x] A project with a tag-pinned `Dockerfile` and `build: .` compose services onboards and scans without any hand-written digest.
- [x] No `sha256:` value is written into `.vuelta.yaml` by onboarding.
- [x] The scan result records intent reference, resolved digest, platform, timestamp, and tier.
- [x] Tier 3 output states that the base image was scanned, not the built artifact.
- [x] A Dockerfile installing OS packages produces the downgraded tier-3 wording.
- [x] A changed base-image digest between two scans of the same project is surfaced as drift.
- [x] Tier 4 skips are structured in the JSON envelope and consumable by `vuelta-scheduler`.
- [x] `--require-image-scan` turns a tier-4 skip into a non-zero exit.
- [x] An explicit but malformed digest in config still fails hard, as today.
- [x] Resolution performs no network access outside the configured egress path.
- [x] Covered by a test or manually verified via `docker compose run --rm test`.

## Out Of Scope

Scanning the *actual built artifact* for `build: .` projects. That image never reaches a registry, so it would require building the user's project locally and scanning via `--image-src docker` — a materially larger trust and runtime cost. Tier 3 is the deliberate approximation until that is taken on separately.

## Related

- Bug: `docs/backlog/bugs/26-07-26-app-runtime-image-error-misattributed.md`
- Fail-open stance: `docs/done/short/19-07-26-app-phase1-1-scan-failopen-audit.md`
- Capability vocabulary: `docs/product/architecture/ecosystem-adapters.md`

## Implementation Notes

- `internal/config/config.go`: `validateWorkspace` no longer requires `docker_images.runtime_images` for the docker stack; a new `validateRuntimeImageReference` accepts a bare tag as intent but still hard-rejects a value that attempts a digest pin (`@...`) without matching the exact `@sha256:<64 hex>` grammar.
- `internal/configinit/init.go`: `dockerRuntimeImages` now records every external `FROM` reference (tag or digest), tracking `AS <name>` build-stage aliases so an internal multi-stage reference is never mistaken for an external image, and excluding `scratch`.
- `internal/vulnscan/vulnscan.go`: replaced `imageDigests` with `collectImageIntents`, which classifies every reference into `TierExactDigest` / `TierExplicitTag` / `TierBaseImageTag`. Resolution reuses Trivy's own registry call: scanning a tag already requires Trivy to resolve it to a manifest digest to pull the image, and Trivy reports that digest in `Metadata.RepoDigests`, which `extractRepoDigest` reads — no second client or host-side `docker manifest inspect` call was added. A digest-pinned (tier 1) scan failure is still a hard failure, unchanged; a tag (tier 2/3) resolution failure becomes a structured `ImageSkip` (tier 4) instead, since "unreachable private registry" is an explicitly named tier-4 condition and is not reliably distinguishable from a scan error at this layer — the skip stays safe because it is always loud (human output, JSON envelope) and gateable (`--require-image-scan`), so it cannot silently degrade into fail-open. `osPackageInstallPattern` statically detects `RUN apk/apt/yum/dnf/microdnf install` to downgrade tier-3 wording.
- `internal/projectstate/imagescan.go` (new): `.vuelta/last-image-scan.json` records each resolved reference/platform/digest so the next scan can diff against it; `internal/projectstate/state.go`'s atomic-write logic was factored into a shared `writeProtectedFile` helper reused by both the Markdown report and this new state file.
- `cmd/vuelta/scan.go`: threads `[]vulnscan.ImageResolution`/`[]vulnscan.ImageSkip` through the vulnerability stage into a new `scanResult.ImageScans` field (`image_scans` in the JSON envelope), computes drift against the persisted state, adds `--require-image-scan` (exit code 7) and always-visible human notes for tier-3 base-image proxies, tier-4 skips, and drift.
- `docs/product/architecture/image-digest-resolution.md` (new): documents the ladder, the intent/resolution split, the Trivy-reuse resolution mechanism, and the tier-3 honesty rule.
- Renamed/rewrote `TestSelectScanConfigurationMissingRuntimeDigestSurfacesValidationNotAmbiguity` (which asserted the old hard-failure behavior this task removes) to `TestSelectScanConfigurationTagPinnedDockerfileOnboardsWithoutHandDigest`, asserting the new onboarding success and the no-digest-written invariant.

Verified: `docker compose run --rm build`, `docker compose run --rm test` (all packages pass), and `docker compose run --rm lint` (0 issues).

[Short summary](../short/26-07-26-app-image-scan-digest-resolution.md)
