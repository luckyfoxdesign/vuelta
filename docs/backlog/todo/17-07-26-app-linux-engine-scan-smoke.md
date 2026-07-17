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
  - docs/backlog/todo/17-07-26-app-self-contained-package-scanner-images.md
  - docs/backlog/todo/security/16-07-26-app-docker-context-identity.md
source:
  kind: discussion
---

# Run the real-engine acceptance matrix on Linux Docker Engine

**Status:** todo, not started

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
2. Run `scripts/real-engine-acceptance.sh` there against the same four
   profiles verified on macOS (node/pnpm, node/npm, python/poetry,
   python/uv), building/pushing images to whatever registry that host can
   reach (coordinate with
   `17-07-26-app-self-contained-package-scanner-images.md` if released
   images already exist by then).
3. Record and fix any Linux-Engine-specific compatibility gaps the same way
   the macOS pass did — as concrete, reproduced findings, not assumptions.
4. Confirm the default `/var/run/docker.sock` path documented in
   `docs/runbook-local.md` is correct for the environment actually tested;
   correct the runbook if not.
5. If `linux/amd64` and `linux/arm64` behave differently for any profile,
   note that explicitly rather than assuming arm64 parity.

## Definition Of Done

- [ ] The real-engine acceptance matrix passes on a real Linux Docker Engine
  host for every profile already verified on macOS Docker Desktop.
- [ ] Any Linux-specific compatibility gap found is fixed or, if it needs
  its own follow-up, written up the same way as
  `17-07-26-app-node-bun-and-pip-tools-scan-gaps.md`.
- [ ] `docs/runbook-local.md`'s Linux Docker Engine guidance matches what was
  actually verified.

## Related

- macOS baseline: `docs/done/long/17-07-26-app-real-engine-scan-acceptance-matrix.md`
- Released images (may block registry access on the Linux host):
  `17-07-26-app-self-contained-package-scanner-images.md`
- Docker endpoint/context handling: `security/16-07-26-app-docker-context-identity.md`
