---
type: done_long
status: done
project: app
created: 2026-12-03
area:
  - security
  - toolchain
  - containers
related_code:
  - app/internal/toolchain/build.go
  - app/internal/egress/egress.go
  - app/scanner-images/node-ncu.Dockerfile
  - app/scanner-images/node-pnpm.Dockerfile
source:
  kind: observation
---

**Commits:**
- app `32f5440` — "fix: build scanner and egress images without forced registry pulls"

# Repair toolchain build cannot run behind a TLS-intercepting proxy with rate-limited Docker Hub

**Status:** done — app branch `fix/toolchain-build-offline-base`
(base `fix/machine-ca-trust` 99e2c7b); gates green
**Last checked:** 2026-12-06

## Goal

`vuelta fix` for a Node package finding builds its default repair toolchain
inside a sandbox whose egress goes through an explicitly trusted machine proxy CA
and whose shared IP is rate-limited by Docker Hub, so the finding gets a repair
instead of `package_environment_unavailable`.

## Context

- Observed by an external consumer (a scheduled cloud agent that runs the pinned
  binary `99e2c7b`): `vuelta fix` returns exit 6 with reason
  `package_environment_unavailable`. `--verbose` showed the build of
  `scanner-images/node-ncu.Dockerfile` failing with `429 Too Many Requests` from
  Docker Hub.
- The consumer pre-built `node:22-bookworm-slim` locally under the same tag with the
  proxy CA and `NODE_EXTRA_CA_CERTS`. The result did not change. Source explains why:
  - `internal/toolchain/build.go:244` runs `docker build --pull`, which always
    resolves the base image from the registry and ignores a usable local image;
  - `node-ncu.Dockerfile` (and the other scanner images) start with
    `# syntax=docker/dockerfile:1.7`, which makes BuildKit pull the frontend image
    from Docker Hub on every build;
  - `update.egress.ca_certificate_file` reaches run containers (`updater`,
    `vulnscan`) but not the toolchain build, so `npm install` in `RUN` cannot
    verify TLS behind the proxy even when the base pull succeeds;
  - `internal/egress/egress.go:302` builds the egress proxy with `--pull` as well
    (digest-pinned `golang` base), a second Docker Hub request.
- The cached path (`vuelta-scanner-cache:<key>`) skips the build, but a consumer
  must not forge that tag: it would bypass `validateBuiltDefault`.
- Related: `docs/backlog/bugs/30-11-26-app-machine-ca-container-trust.md` (CA for
  run containers).

## Non-goals

- No TLS bypass, no project-controlled trust or base images, no registry credentials.
- No change to image pins, container limits or managed egress of run containers.

## Invariants

- Builds stay reproducible: a base image is accepted only by an explicit reference
  the profile resolves; the built image still passes `validateBuiltDefault`.
- Machine CA trust in the build is opt-in through `update.egress.ca_certificate_file`
  and uses the same admission rules as run containers; unset keeps current behavior.
- No certificate bytes or raw proxy diagnostics in logs or the cache key.

## Implementation Steps

1. Decide pull policy: build without forced `--pull` when the base reference is
   present locally (or pin the base by digest and pull only when absent).
2. Remove or pin the `# syntax` frontend so the build makes no extra registry request.
3. Pass the admitted machine CA into the toolchain build (build secret or
   read-only build context file) so `npm install` verifies TLS through the proxy.
4. Apply the same pull policy to the egress proxy build.
5. Regression tests: no `--pull` with a present local base; CA reaches the build
   only when configured; cache key unaffected by CA bytes.

## Definition Of Done

- [x] Toolchain and egress proxy builds make no Docker Hub request when their base
  images are present locally.
- [x] With `ca_certificate_file` set, the Node toolchain build installs npm and ncu
  through a TLS-intercepting proxy with verification on.
- [x] Unset CA and absent local images keep current behavior.
- [x] Repo gates (`test`, `lint`, `build`) pass.

## Implementation Notes (2026-12-06)

- `--pull` removed from `internal/toolchain/build.go` and `internal/egress/egress.go`;
  `# syntax=docker/dockerfile:1.7` removed from all scanner Dockerfiles (none used
  1.7-only features).
- CA: `containertrust.Load` (same admission as run containers) runs before the
  build only on a cache miss; a `containertrust.Temporary` copy outside the build
  context is passed as `--secret id=vuelta_machine_ca,src=...` and removed after.
  `node-ncu`/`node-pnpm` mount it with `required=false` only for the install `RUN`
  and set `NODE_EXTRA_CA_CERTS` only when the secret is non-empty. Cache key
  unchanged by CA; Bun/Python builds do not receive it (out of scope).
- Evidence (OrbStack, Docker 29.8.2, BuildKit docker driver):
  - local-only base tag `vuelta-local-only/node:22-acceptance`: new build succeeds,
    old `--pull` build fails with `pull access denied`;
  - `alpine:3.20@sha256:...` present by its own name: no-pull build has 0 registry
    `[auth]` steps, `--pull` has 1. A digest-pinned base present only under another
    repository name still triggers registry lookups (documented in README);
  - mitmproxy as TLS-intercepting proxy: without CA npm fails with
    `UNABLE_TO_VERIFY_LEAF_SIGNATURE`; with the secret npm 10.9.2 + ncu 22.2.9 and
    pnpm 9.15.0 install (15 registry flows via proxy); the image has no
    `/run/secrets`, no `NODE_EXTRA_CA_CERTS`, no cert bytes in history; hardened
    `ncu --version` smoke passes.
- Gates: `test`, `lint` (0 issues), `race` (toolchain/egress/remediation), `build`.
  `gofmt -l` flags `internal/projectstate/imagescan.go`, pre-existing on 99e2c7b.

## Found Along The Way (not fixed here)

- `dockerexec` gives Docker a private empty `DOCKER_CONFIG`, so the CLI does not
  find buildx installed under `~/.docker/cli-plugins` (OrbStack/Docker Desktop on
  macOS) and falls back to the legacy builder, which rejects `--progress` already
  passed by `buildDefault`. Embedded toolchain builds therefore fail on such hosts
  regardless of this task; Linux hosts with buildx in system plugin dirs are fine.
  Candidate separate bug.

## Related

- `docs/backlog/bugs/30-11-26-app-machine-ca-container-trust.md`

[Short summary](../short/03-12-26-app-toolchain-build-forced-pull.md)
