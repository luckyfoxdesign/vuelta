---
type: architecture
status: done
project: app
created: 2026-07-26
area:
  - cli
  - scanning
  - ux
  - dx
source:
  kind: task
related_code:
  - app/internal/vulnscan/vulnscan.go
  - app/internal/config/config.go
  - app/internal/configinit/init.go
  - app/internal/projectstate/imagescan.go
  - app/cmd/vuelta/scan.go
---

# Image digest resolution ladder

**Decision:** `.vuelta.yaml` records intent for a Docker image (a tag, or an
explicit digest for a project that genuinely pins one). A human never
hand-pastes a `sha256:` digest into config. The scanner resolves intent to an
exact digest per scan, records what it actually scanned in the scan result,
and only skips — loudly, structurally — when nothing is resolvable.

## Why intent/resolution are split

Writing a resolved digest back into `.vuelta.yaml` at onboarding time would
create a silently frozen pin: months later the tool scans a stale image
while the project believes it is covered. That is fail-open in slow motion,
which [`19-07-26-app-phase1-1-scan-failopen-audit`](../../done/short/19-07-26-app-phase1-1-scan-failopen-audit.md)
already established as unacceptable here.

So, mirroring the manifest/lockfile split this tool already reasons about for
package dependencies:

- `.vuelta.yaml` (`docker_images.runtime_images`) holds the human-readable,
  git-diffable **intent**: a tag, or an explicit digest.
- Resolution happens per scan. The **resolved digest** is recorded in the
  scan result (`internal/projectstate`, `.vuelta/last-scan.md`, and the JSON
  envelope) — an audit record, in the place audit records belong.

This also turns base-image drift into a reportable event: the previous scan
resolved to digest X, this one resolves to digest Y. With a hand-pasted pin
that signal is unobtainable.

## Resolution ladder

Replaces a previous binary works/does-not-work outcome (any non-digest image
reference was a hard validation or scan failure):

1. **Exact digest in config or a Dockerfile/compose file** (`TierExactDigest`)
   — scanned as-is. Unchanged from prior behavior: a scan failure here is
   still a hard failure.
2. **Explicit `image:` tag in compose, or an explicit tag in
   `docker_images.runtime_images`** (`TierExplicitTag`) — resolved, then
   scanned. This is the artifact actually deployed; the strongest claim the
   tool can make.
3. **`FROM <tag>` in a Dockerfile whose compose service uses `build: .`**
   (`TierBaseImageTag`) — resolved and scanned as the base image, explicitly
   labelled as a proxy for the built artifact, not the artifact itself.
4. **Nothing resolvable** (`FROM scratch`, no image reference detected at
   all, or a tag/registry that does not resolve — e.g. an unreachable
   private registry) — a structured, visible skip. Never a hard failure,
   never a bare warning string.

## No separate resolution call

Resolving a tag to a digest reuses Trivy's own registry resolution: Trivy
already has to resolve a tag to a manifest digest to pull and scan it, and it
reports that resolved digest back in its JSON output's
`Metadata.RepoDigests`. `internal/vulnscan` reads it from there
(`extractRepoDigest`) instead of adding a second client or a host-side
`docker manifest inspect` call. Scanning a tag is the same trivy invocation,
over the same `--image-src registry` / egress-proxied path, that digest
scanning already used — resolution introduces no new trust boundary and no
extra network round trip.

Consequently: **tier 1 failures stay hard failures** (unchanged from prior
behavior), but **a tier-2/3 (tag) resolution failure is a tier-4 skip**, not
a hard failure. This is the deliberate design for satisfying "unreachable
private registry" as a named tier-4 condition without conflating it with a
transient infra blip: the skip is always loud (human output, JSON envelope,
`.vuelta/last-scan.md`) and gateable (`--require-image-scan` turns it into a
non-zero exit), so it cannot silently degrade into fail-open the way a
swallowed error would.

## Tier-3 honesty requirement

For tier 3 the tool scans the base image, *not* the project's built
artifact. Human output and the JSON envelope (`image_scans[].base_image_only`)
say so plainly. The Dockerfile is already in the validated scan bundle, so a
`RUN apk add` / `apt-get install` / `yum install` / `dnf install` /
`microdnf install` line is statically detectable
(`osPackageInstallPattern`); when present, the base image's OS-package
surface only approximates the built artifact's, and the tool downgrades its
wording accordingly (`image_scans[].os_packages_installed`) rather than
claiming full coverage.

Multi-stage `FROM <stage> AS <name>` build stages are not external images:
`collectImageIntents` (vulnscan) and `dockerRuntimeImages` (configinit) both
track `AS` aliases and exclude a later `FROM` that references one, so an
internal build stage is never scanned as if it were a registry image.

## What gets recorded

Each scan resolution records reference, resolved digest, platform,
resolution tier, and (for tier 3) the originating Dockerfile — in
`.vuelta/last-scan.md`, the JSON envelope (`image_scans[]`), and
`.vuelta/last-image-scan.json` (`internal/projectstate`), the last of which
exists purely so the *next* scan can diff against it. When a tier-2/3
reference resolves to a different digest than the last recorded resolution,
that is surfaced as a distinct `drift` field and warning — not silently
absorbed into "scan succeeded."

## Gating a tier-4 skip

`vuelta scan --require-image-scan` turns any tier-4 skip into exit code 7.
Without the flag, a tier-4 skip is visible (human notes, JSON
`image_scans[].status == "skipped"`, `summary.image_scan_skipped`) but does
not fail the scan — matching how `--fail-on vulnerabilities` is opt-in for
vulnerability findings.

## Out of scope

Scanning the *actual built artifact* for `build: .` projects. That image
never reaches a registry, so it would require building the user's project
locally and scanning via `--image-src docker` — a materially larger trust
and runtime cost. Tier 3 is the deliberate approximation until that is taken
on separately.
