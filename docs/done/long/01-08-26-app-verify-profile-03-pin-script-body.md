**Commits:**
- app `3832693` — "feat: pin verification script bodies"

---
type: task
status: todo
project: app
created: 2026-08-01
area:
  - security
  - supply-chain
  - configuration
related_code:
  - app/internal/config/config.go
  - app/internal/testrunner
  - app/internal/updatesnapshot
related_docs:
  - docs/ideas/app-verification-profile-autogeneration.md
source:
  kind: discussion
---

# Verify profile 03 — pin the script body against silent drift

**Status:** todo, not started
**Order:** 3 of 4. Follow-up; needs 02, which is where the hash is recorded.
**Last checked:** 2026-08-01

## Goal

Detect when the manifest script behind an approved verification step changes
after approval, so a `ready` profile keeps meaning what the operator approved.

## Context

A verification step stores argv, not behavior. `["npm", "run", "build"]` is
stable while the `build` script body in `package.json` can be rewritten at any
time. Nothing records what that body said at approval, so a change from
`vite build` to any other non-shell command passes silently.

What is already covered: `validatePackageVerificationCommand`
(`app/internal/config/config.go:1002`) re-reads `package.json` on every config
load and re-applies `safePackageVerificationScript`
(`config.go:1051`), which rejects shell metacharacters, `$`, redirection, and
`dev`/`watch`/`serve`/`start`/`preview`/`interactive` wording. So the
"rewrite `build` into `curl … | sh`" class is blocked continuously, not just at
approval.

What is not covered: any body change that stays inside that safe shape. The
operator approved one command and a later commit can substitute another,
without re-approval and without a diagnostic. This gap exists today with
hand-written profiles and is not introduced by generation; it is also the one
risk that a draft/approve gate does not close, since approval happens once
while the script can change afterwards.

Precedent for the contract: update snapshots already pin resolved inputs and
reject drift at run time.

## Implementation Steps

1. Record a hash of the resolved script body in the verification step when a
   profile is approved. Version the field so existing `ready` profiles remain
   loadable.
2. Recompute and compare on config load and before `RunProfileWithDocker`.
   On mismatch, fail closed with the step name and an explicit re-approval
   instruction; never print the script body.
3. Treat a profile without a recorded hash as legacy: warn, do not fail, and
   let the promotion command from
   `01-08-26-app-verify-profile-02-project-local-promotion.md` add it.
4. Decide and document whether drift blocks `update` only, or `scan` reports it
   as a diagnostic as well.
5. Cover the non-`package.json` case: steps whose argv maps to no manifest
   script have nothing to pin and must remain valid.

## Definition Of Done

- [ ] An approved step records a hash of its script body.
- [ ] Changing the body to a different safe command fails closed with a named
      step and a re-approval instruction.
- [ ] The script body never appears in output or logs.
- [ ] Profiles without a hash keep working with a warning.
- [ ] Steps not backed by a manifest script are unaffected.
- [ ] `docker compose run --rm test`, `race`, `lint`, and `build` pass.

## Regression Tests

- Unchanged body passes; whitespace-only change is classified deliberately and
  the choice is tested.
- Safe-to-safe body substitution is rejected.
- Legacy profile without a hash warns and runs.
- Re-approval refreshes the hash and restores a passing state.
- Deleting the script fails closed with the existing missing-script error, not
  a hash error.

## Related

- Source idea and risk analysis:
  `docs/ideas/app-verification-profile-autogeneration.md`
- Adds the hash at approval time:
  `01-08-26-app-verify-profile-02-project-local-promotion.md`

[Short summary](../short/01-08-26-app-verify-profile-03-pin-script-body.md)
