---
type: done_long
status: done
project: app
created: 2026-07-18
area:
  - testing
  - local-development
  - compatibility
  - bugfix
related_code:
  - app/cmd/vuelta
  - app/internal/configinit
  - app/internal/dockerexec
  - app/internal/gitexec
  - app/internal/gitops
  - app/internal/updater
  - app/scanner-images
source:
  kind: local-test
---

**Commits:**
- app `6ac01aa` — "fix: make local npm dry-runs verifiable"

# Stabilize the local Vuelta flow against `dev/donutsvg`

**Status:** done
**Last checked:** 2026-07-19

## Goal

Run the real local `config init -> config validate -> scan -> snapshot load ->
update --dry-run` flow against `dev/donutsvg`, reproduce any blockers, and fix
the application until the supported local workflow succeeds.

## Constraints

- Never read or print `.env*`, credentials, private keys, or package-manager
  authentication files.
- Do not mutate the `donutsvg` working tree during discovery or dry-run checks.
- Use Docker for Vuelta build, test, lint, and runtime checks.
- Keep fixes scoped to reproduced local failures.

## Plan

1. Inspect the documented local workflow and both repositories' non-secret
   project metadata and instructions.
2. Establish clean baselines and identify the correct supported Vuelta profile
   for `donutsvg`.
3. Run the local end-to-end flow and capture safe diagnostics.
4. Fix reproduced Vuelta bugs with focused regression tests.
5. Re-run the local flow, Docker tests, race checks where relevant, and lint.

## Definition Of Done

- [x] Vuelta can initialize or validate a safe config for `dev/donutsvg`.
- [x] Package candidate scan completes locally using the intended hardened
      scanner path.
- [x] Snapshot load and `update --dry-run` complete without mutating `donutsvg`.
- [x] Every reproduced Vuelta defect has regression coverage.
- [x] Docker test and lint checks pass.

## Verification Result

- A clean temporary Git fixture was created from the tracked `donutsvg` tree,
  with its own bare `origin/main` and the dedicated `compose.verify.yml`.
- `project add` discovered the Node/npm toolchain and ready Compose build step.
- `scan --only packages` created a ready snapshot for `canvg` 4.0.3 with
  verified release age.
- `update --dry-run` completed with verification passed and without commit or
  push; only `package.json` and `package-lock.json` changed in the sandbox.
- `docker compose run --rm test`, `race`, and `lint` all passed.

[Short summary](../short/18-07-26-app-donutsvg-local-smoke-fixes.md)
