**Commits:**
- app `be191cf` — "feat: approve project verification profiles"

---
type: task
status: todo
project: app
created: 2026-08-01
area:
  - configuration
  - operator-experience
related_code:
  - app/cmd/vuelta/scan.go
  - app/cmd/vuelta/project.go
  - app/internal/configinit/edit.go
  - app/internal/config/project.go
related_docs:
  - docs/ideas/app-verification-profile-autogeneration.md
  - docs/done/short/24-07-26-app-project-local-config-auto-scan.md
source:
  kind: observation
---

# Verify profile 02 — give `.vuelta.yaml` a path from scan_only to ready

**Status:** todo, not started
**Order:** 2 of 4. Ships together with 01; neither is usable without the other.
**Last checked:** 2026-08-01

## Goal

Let an operator promote a project-local `.vuelta.yaml` from `scan_only` to a
`ready` verification profile through an explicit, confirmed command, instead
of editing the file by hand.

## Context

`update` resolves its policy from the project-local `.vuelta.yaml` and refuses
to run without one (`app/cmd/vuelta/update.go:141`). That file is created
during onboarding from the detected workspace
(`app/cmd/vuelta/scan.go:606-611`), and detection can only produce `ready` when
`Input.VerificationNames` is non-empty (`app/internal/configinit/init.go:487`).
`scan` has no such flag, so every auto-created `.vuelta.yaml` is `scan_only`.
`configinit.PlanProjectConfigWrite` is a no-overwrite writer
(`app/internal/configinit/edit.go:240`), so the file is never upgraded later.

`project add --verification NAME` does build a `ready` profile, but it writes
the **machine** config (`app/cmd/vuelta/project.go:216`), which is a different
file from the one `update` reads. There is therefore no CLI path at all from a
project-local `scan_only` to `ready`.

`dev/donutsvg` demonstrates the dead end: a hand-written `compose.verify.yml`
is present, yet `.vuelta.yaml` still reads `state: scan_only`, and no command
can change that.

Consequence: `01-08-26-app-verify-profile-01-generate-hardened-compose.md` unblocks
nothing on its own. These two tasks ship together or the workflow stays manual.

## Implementation Steps

1. Add `vuelta project verify approve [--directory PATH] [--verification NAME]`
   operating on the project-local `.vuelta.yaml`. Reuse
   `configinit.verificationCandidates` and `buildVerification` rather than
   duplicating detection.
2. Print the resolved steps and a config diff, and require `--yes` or
   interactive confirmation, matching `project add`
   (`app/cmd/vuelta/project.go:244-256`).
3. Validate the resulting profile through `testrunner.ValidateProfile` before
   writing, so an unusable profile is rejected at approve time rather than at
   update time.
4. Extend the project-config writer with an explicit, confirmed in-place
   update path. Keep the no-overwrite default for onboarding; only this
   command may rewrite an existing `.vuelta.yaml`, and only the `verification`
   block.
5. Fail closed with an actionable message when no Compose file declares a
   verification service, pointing at `project verify init`.
6. Leave `scan` unchanged: onboarding continues to write `scan_only`, and no
   command writes a `ready` profile without explicit confirmation.
7. Do not add a third `verification.state`. `scan_only` plus an unreferenced
   generated Compose file already expresses "prepared but not approved", and a
   new state would touch the config schema, migration, every state switch in
   `scan.go`, the `scan --json` contract, and the scheduler.

## Definition Of Done

- [ ] A project onboarded as `scan_only` reaches `ready` through one confirmed
      command, with no hand editing.
- [ ] `dev/donutsvg` promotes using its existing hand-written
      `compose.verify.yml` without regenerating it.
- [ ] The command refuses to proceed without confirmation and prints the exact
      steps it would write.
- [ ] Onboarding still writes `scan_only`; no path produces `ready` implicitly.
- [ ] Only the `verification` block is rewritten; other fields are preserved
      byte-for-byte.
- [ ] A profile failing `ValidateProfile` is rejected before any write.
- [ ] No new `verification.state` value is introduced.
- [ ] `docker compose run --rm test`, `race`, `lint`, and `build` pass.

## Regression Tests

- Promotion writes `ready` and leaves every other `.vuelta.yaml` field
  unchanged.
- Promotion without `--yes` in a non-interactive shell fails and writes
  nothing.
- Promotion with no verification service present fails closed and names
  `project verify init`.
- Onboarding a fresh project still yields `scan_only`.
- A rejected profile leaves the previous `.vuelta.yaml` intact.

## Related

- Produces the file this task consumes:
  `01-08-26-app-verify-profile-01-generate-hardened-compose.md`
- Source idea: `docs/ideas/app-verification-profile-autogeneration.md`
- Project-local config origin:
  `docs/done/short/24-07-26-app-project-local-config-auto-scan.md`

[Short summary](../short/01-08-26-app-verify-profile-02-project-local-promotion.md)
