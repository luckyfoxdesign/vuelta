**Commits:**
- app `c5bb5c7` — "feat: prepare clean verification dependencies"

---
type: task
status: wip
project: app
created: 2026-08-04
area:
  - cli
  - verification
  - sandbox
  - supply-chain
related_code:
  - app/cmd/vuelta/project_verify.go
  - app/cmd/vuelta/update.go
  - app/internal/configinit/verify.go
  - app/internal/pipeline/pipeline.go
  - app/internal/testrunner/testrunner.go
  - app/internal/verificationprep/verificationprep.go
related_docs:
  - docs/done/long/01-08-26-app-verify-profile-01-generate-hardened-compose.md
  - docs/done/long/01-08-26-app-verify-profile-02-project-local-promotion.md
  - docs/done/long/04-08-26-app-review-project-stack-drift-cli-resolution.md
source:
  kind: observation
---

# Make generated verification runnable in a clean tracked-files-only sandbox

**Status:** implemented, awaiting completion
**Last checked:** 2026-08-12

## Goal

Make a CLI-generated verification profile reliably execute package build/test
commands from the clean tracked-files-only sandbox used by `update local`,
without depending on host `node_modules`, weakening Compose isolation, or
silently enabling package lifecycle scripts.

## Context

`vuelta project verify init` currently generates a hardened
`compose.verify.yml` that bind-mounts the project and runs a selected command
such as `npm run build`. The service has an internal-only network and the
pipeline sandbox contains only tracked files, so a clean checkout has no
installed package dependencies.

This fails for ordinary build scripts that invoke a dev dependency. It is
especially visible for Docker-only updates in hybrid Docker/Node repositories:
the Docker digest updater correctly changes only `Dockerfile`, but no package
mutation runs beforehand to prepare dependencies. Verification therefore
fails after the update and allowlist audit have succeeded, and Vuelta rolls
the operation back without a commit or push.

The issue was reproduced through the real CLI on
`dev/donotremindme/landing`. Its generated profile runs `npm run build`; a
full Docker update reached the verification gate and failed there from a clean
tracked-files-only sandbox. `dev/donutsvg` uses the same generated profile
shape. This is independent of stack-drift detection, Dockerfile case
normalization, and Docker-only toolchain resolution.

## Security And Design Constraints

- Keep the update sandbox sourced only from the snapshot-bound tracked tree;
  never copy host `node_modules` or other untracked project state.
- Do not expose `.env` files, host credentials, package-manager credentials,
  Docker sockets, or unrestricted host paths to verification.
- Preserve digest-pinned images, non-root execution, read-only rootfs,
  dropped capabilities, resource limits, bounded output, and cancellation.
- Dependency acquisition must use an explicit, auditable egress policy and be
  bound to the scanned manifest, lockfile, platform, and toolchain identity.
- Package lifecycle scripts remain blocked unless the existing explicit
  authorization contract is deliberately extended and snapshot-bound.
- Do not replace argv execution with an untrusted shell command or concatenate
  repository input into commands.
- A failed preparation or verification step must remain fail-closed and return
  an actionable, secret-safe CLI diagnostic.

## Implementation Steps

1. Add an end-to-end regression fixture for a clean hybrid Docker/Node project
   whose generated `npm run build` requires a dependency from the lockfile.
2. Define ownership of dependency preparation between the updater, pipeline,
   generated Compose profile, and verification runner; document why the
   selected boundary preserves the tracked-files-only and egress contracts.
3. Implement a narrow lockfile-bound preparation path or immutable cached
   artifact that makes dependencies available to verification without copying
   host state or granting the verification service direct unrestricted egress.
4. Bind all new preparation inputs and script authorization to snapshot
   validation so a manifest, lockfile, toolchain, platform, or policy change
   makes the update stale before mutation.
5. Surface distinct secret-safe CLI outcomes for dependency preparation
   failure, verification timeout, and build/test failure.
6. Rebuild `app/cli` and repeat a full scan plus full `update local` on a clean
   real project using only Vuelta CLI commands.

## Definition Of Done

- [x] A profile produced by `vuelta project verify init` can run its approved
      package build/test command in a clean tracked-files-only sandbox.
- [x] The workflow does not read or copy host `node_modules`, `.env` files, or
      credential stores into the sandbox.
- [x] Dependency preparation is lockfile-, platform-, toolchain-, and
      snapshot-bound and uses the configured egress boundary.
- [x] Lifecycle scripts remain fail-closed without explicit authorization.
- [x] Docker-only updates and package updates use the same documented
      verification dependency contract.
- [x] Preparation failure, timeout, and command failure have distinct bounded
      CLI diagnostics and leave the real checkout unchanged.
- [x] Regression tests cover success, stale inputs, denied egress, denied
      scripts, timeout/cancellation, and cleanup.
- [x] Full Docker tests, race tests, lint, and a real CLI scan/update pass.

## Implementation Result

The pipeline now owns an explicit dependency-preparation stage between the
post-update security check and offline verification. The stage uses the exact
snapshot-selected toolchain, the managed registry egress boundary, and
adapter-owned frozen install argv. npm and pnpm lifecycle scripts are always
disabled. Admitted manifest, lock, and reviewed manager-config hashes are
checked again after preparation; workspace/local-path inputs fail closed.

Hybrid Docker-owned projects derive this dependency contract from their
approved verification argv, so their Node manifest, lockfile, platform,
toolchain, preparation policy, and script approval all participate in
snapshot staleness validation even when package updates are not enabled.

On 2026-08-12, the rebuilt Darwin CLI completed a full scan and
`update local --dry-run` against the clean `dev/donotremindme/landing`
repository. Snapshot `qdmbeN6J64eY1kJntLj9oA` prepared npm dependencies,
passed `npm run build`, reported `tests: passed`, and created no commit or
push. The real worktree remained clean.

## Related

- Generator implementation:
  `docs/done/long/01-08-26-app-verify-profile-01-generate-hardened-compose.md`
- Promotion implementation:
  `docs/done/long/01-08-26-app-verify-profile-02-project-local-promotion.md`
- Discovery task:
  `docs/done/long/04-08-26-app-review-project-stack-drift-cli-resolution.md`

[Short summary](../short/04-08-26-app-verify-profile-05-clean-sandbox-dependencies.md)
