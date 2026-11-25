---
type: task
status: todo
project: app
created: 2026-07-17
area:
  - testing
  - acceptance
  - compatibility
  - containers
related_code:
  - app/internal/testfixture
  - app/internal/toolchain
  - app/acceptance
  - app/scripts/real-engine-acceptance.sh
related_docs:
  - docs/done/long/17-07-26-app-real-engine-scan-acceptance-matrix.md
  - docs/done/long/17-07-26-app-phase1-3-self-contained-package-scanner-images.md
  - docs/done/long/19-07-26-app-phase1-5-python-requirements-package-scan.md
  - docs/done/long/19-07-26-app-phase1-6-adhoc-docker-scan-bootstrap.md
  - docs/done/long/19-07-26-app-phase1-7-config-schema-migration.md
  - docs/done/long/19-07-26-app-phase1-8-park-phase2-code.md
  - docs/done/long/16-07-26-app-docker-context-identity.md
source:
  kind: discussion
---

# Run the real-engine acceptance matrix on Linux Docker Engine

**Status:** todo — Linux/amd64 verified; Linux/arm64 deferred until a native host is available
**Last checked:** 2026-07-29
**Order:** фаза 1, шаг 9 — финальная верификация после завершения шагов 2–8.
До неё полный Linux matrix гонять смысла мало: resolver, Python contracts,
installed-CLI Docker bootstrap и config contract ещё меняются.

**Scope note (2026-07-19):** per
`docs/product/architecture/app-boundaries-and-trust-model.md` (фаза 1 — только
scan) приоритет — прогон `config validate → scan → snapshot load`; ветка
`update --dry-run` в матрице опциональна до фазы 2.

## Current scope — SM-04.13, 2026-11-25

This task remains relevant for vulnerability scanning and `fix`. Prior package-candidate,
snapshot/update-dry-run and verification-profile matrix requirements are superseded.
Use `scan --read-only --json` and fresh isolated repair inputs via the retained
`app/scripts/real-engine-acceptance.sh` (no matrix argument). Preserve native Linux
Engine coverage, endpoint identity, resource cleanup and daemon-aware memory limits.
Ubuntu amd64 read-only acceptance passed in SM-04.1; native arm64 and broader repair/resource
coverage remain separate requirements. Do not restore scheduler/history/update orchestration.

## Goal

The real-engine acceptance matrix (`app/scripts/real-engine-acceptance.sh` +
`app/acceptance/`) has only ever been run against Docker Desktop on macOS
arm64. Prove the same `config validate → scan --only packages → snapshot load
→ update --dry-run` flow on a Linux Docker Engine host, on both `linux/amd64`
and `linux/arm64` where applicable, using a non-production Linux box — not
`paceme-prod` or any other shared/production host.

## Context

`docs/done/long/17-07-26-app-real-engine-scan-acceptance-matrix.md` closed
the macOS Docker Desktop arm64 side of this work: the harness itself, plus
four verified toolchain profiles (node/pnpm, node/npm, python/poetry,
python/uv). It deliberately did not touch Linux, per explicit instruction to
keep host-level Docker Desktop work scoped to that machine and handle
Linux/Windows separately.

Linux Docker Engine differs from Docker Desktop in ways the harness has
already had to account for once (see the done doc's compatibility-gap list):
different default socket path and context handling, no Docker Desktop VM
layer, and potentially different Compose plugin availability. Nothing
guarantees the macOS-verified profiles behave identically on Linux without
actually running them there.

## Implementation Steps

1. Provision or identify a disposable/non-production Linux Docker Engine
   host (or CI runner) for this — do not use `paceme-prod`.
2. Run `scripts/real-engine-acceptance.sh` there against every phase-1
   supported profile: the macOS baseline (node/pnpm, node/npm,
   python/poetry, python/uv) plus the Python requirements profile completed
   in step 5. Build images locally through the adaptive resolver using the
   embedded inputs from
   `17-07-26-app-phase1-3-self-contained-package-scanner-images.md`.
3. Record and fix any Linux-Engine-specific compatibility gaps the same way
   the macOS pass did — as concrete, reproduced findings, not assumptions.
4. Confirm the default `/var/run/docker.sock` path documented in
   `docs/runbook-local.md` is correct for the environment actually tested;
   correct the runbook if not.
5. If `linux/amd64` and `linux/arm64` behave differently for any profile,
   note that explicitly rather than assuming arm64 parity.

## Definition Of Done

- [x] The real-engine acceptance matrix passes on a real Linux Docker Engine
  host for every profile supported at the end of phase 1 on `linux/amd64`.
- [x] Any Linux-specific compatibility gap found is fixed or, if it needs
  its own follow-up, written up the same way as
  `17-07-26-app-node-bun-and-pip-tools-scan-gaps.md`.
- [x] `docs/runbook-local.md`'s Linux Docker Engine guidance matches what was
  actually verified.
- [ ] The matrix passes on a native Linux/arm64 Docker Engine host.

## Linux/amd64 Findings

The matrix was run sequentially on Docker Engine 29.6.1, API 1.55,
`linux/amd64`, using the default `/var/run/docker.sock`. The host was the
Paceme production VPS only after explicit operator approval overriding this
task's non-production preference. To protect existing workloads, each matrix
case ran separately, the outer acceptance container was limited to 512–768
MiB and 0.75 CPU, and production container health and host memory were checked
between cases.

Two compatibility gaps were found and fixed:

1. Poetry, uv and pip-tools fixtures permit Python `>=3.12`, so the adaptive
   resolver correctly selects the newest supported runtime, Python 3.13. The
   matrix still expected `default-python312-*`; its case names and expected
   profile IDs now use `python313`.
2. The generated config pinned an architecture-specific Trivy 0.67.2 arm64
   manifest. On amd64 it failed with `exec format error`, surfaced through the
   database acquisition boundary as `trivy_database_invalid`. The default and
   example config now pin the Trivy 0.72.0 multi-platform OCI index
   `sha256:cffe3f5161a47a6823fbd23d985795b3ed72a4c806da4c4df16266c02accdd6f`,
   which contains both linux/amd64 and linux/arm64 manifests.

No `/var/run/docker.sock` runbook correction was needed.

## Verification

- `python312-requirements` — pass, 28.04 s
- `python313-pip-tools` — pass, 5.59 s after correcting the matrix expectation
- `python313-uv` — pass, 13.43 s
- `python313-poetry` — pass, 20.15 s
- `node22-npm` — pass, 20.53 s
- `node22-pnpm9` — pass, 11.65 s
- `TestRealEngineDockerEndpointIdentity` — pass, 0.29 s
- `TestRealEngineInstalledBootstrapAndAdhocScans` — pass, 29.83 s after the
  multi-platform Trivy correction
- `TestRealEngineStandaloneRequirementsVulnerabilityScan` — pass, 5.96 s
- `docker compose run --rm test`
- `docker compose run --rm lint`
- `docker compose run --rm race go test -race ./internal/configinit ./internal/vulnscan ./internal/scancontainer`
- `git diff --check`

## Remaining

A real Linux Docker Engine `linux/arm64` run has not been performed. The prior
arm64 baseline used Docker Desktop on macOS, so it does not prove parity with
a native Linux/arm64 Engine.

## Related

- macOS baseline: `docs/done/long/17-07-26-app-real-engine-scan-acceptance-matrix.md`
- Local scanner image build inputs:
  `17-07-26-app-phase1-3-self-contained-package-scanner-images.md`
- Docker endpoint/context handling:
  `docs/done/long/16-07-26-app-docker-context-identity.md`
