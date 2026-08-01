**Commits:**
- app `8a27d61` — "feat: generate hardened verification compose"

---
type: task
status: todo
project: app
created: 2026-08-01
area:
  - automation
  - configuration
  - operator-experience
related_code:
  - app/internal/configinit
  - app/internal/toolchain
  - app/internal/ecosystems
  - app/internal/testrunner
  - app/cmd/vuelta/project.go
related_docs:
  - docs/ideas/app-verification-profile-autogeneration.md
  - app/config.example.yaml
source:
  kind: discussion
---

# Verify profile 01 — generate the hardened verification Compose service

**Status:** todo, not started
**Order:** 1 of 4. Ships together with 02; it unblocks nothing alone.
**Last checked:** 2026-08-01

## Goal

Remove the only hand-written artifact on the path from `scan_only` to `ready`:
generate `compose.verify.yml` from metadata Vuelta already detects, so an
operator never assembles a hardened Compose service or resolves an image
digest by hand.

## Context

Step generation already exists. `configinit.verificationCandidates`
(`app/internal/configinit/init.go:222`) reads `package.json`, filters the
script body through `safePackageScript` (`init.go:280`), takes argv from the
ecosystem adapter (`init.go:244`), and `buildVerification` (`init.go:473`)
returns a `ready` profile. `project add` already prints a config diff and
requires `--yes` or interactive confirmation (`app/cmd/vuelta/project.go:244`).

That machinery is unreachable because candidates are only offered when a
Compose file already declares a service named `verify`, `verification`, or `ci`
(`init.go:292`). No Compose file means no candidates, and the project stays
`scan_only`.

Every value the generated file needs is already derived somewhere:

| Field | Source |
|---|---|
| image name | `"node:" + runtime + "-bookworm-slim"` (`app/internal/ecosystems/adapters.go:571`) |
| runtime | `engines.node` in `package.json` (`adapters.go:634`), default `22` via `ResolveRuntime` (`adapters.go:566`) |
| image digest | `updater.ResolveDigestViaManifest` (`app/internal/updater/updater_docker_image.go:22`) |
| platform | `Constraints.Platform` from host architecture (`app/internal/toolchain/toolchain.go:147`) |
| user | `User: "10001:10001"` in the toolchain spec (`adapters.go:597`) |
| command | adapter `VerificationCommand(factory)` |
| ecosystem env (`HOME`, `npm_config_cache`) | adapter-owned, differs per package manager |
| working_dir, bind, tmpfs, cap_drop, security_opt, read_only, networks | fixed template |

Confirmed against real projects: `dev/donutsvg` declares
`"engines": {"node": "24.x"}` and its hand-written file pins
`node:24-bookworm-slim`; `dev/iholpro` declares no `engines` and the documented
manual step used `node:22-bookworm-slim`, which is exactly the
`ResolveRuntime` fallback. Both values were derivable.

Generation adds no new authority. `testrunner.validateCompose`
(`app/internal/testrunner/testrunner.go:239`) is a fail-closed allowlist:
unknown fields, YAML anchors/aliases, and any `$` interpolation are rejected;
`build`, `privileged`, `network_mode`, `pid`, `ipc`, `env_file`, `devices`,
`cap_add`, `use_api_socket`, `extends`, `volumes_from`, `configs`, `secrets`,
`ports`, and `expose` are banned; a digest pin, an explicit non-root UID,
`cap_drop: ALL`, `no-new-privileges`, CPU/memory/PID limits, and
`internal: true` networks are required; Compose receives a re-serialized
validated model, never the repository YAML. A generator can only emit what the
validator already accepts.

Verification runs in the sandbox *after* the mutation step executes
`npm install` (`app/internal/pipeline/pipeline.go:186` and `:216`), so
`node_modules` is present and the `internal: true` network is not a blocker.

Resource limits have no derivable source. They are fixed constants in this
task by decision, collected in one place so
`28-07-26-app-adaptive-scanner-memory-budget.md` can replace them in a single
edit. Digest staleness is deliberately out of scope; see
`01-08-26-app-verify-profile-04-image-digest-staleness.md`.

## Implementation Steps

1. Add a Compose template renderer in `configinit` that takes a resolved
   `toolchain.Selection` plus the chosen verification argv and produces the
   service document. Keep ecosystem-specific environment variables
   (`HOME`, `npm_config_cache`, and their pnpm/bun equivalents) in the
   ecosystem adapter, not in the renderer.
2. Resolve the base image digest through `updater.ResolveDigestViaManifest`.
   Fail closed with an actionable error when Docker or the registry is
   unreachable; never emit an unpinned tag.
3. Collect `cpus`, `mem_limit`, and `pids_limit` into one exported constants
   block with a comment pointing at the memory-budget task.
4. Add `vuelta project verify init [--directory PATH] [--script NAME]`. It
   writes only `compose.verify.yml` and never touches `.vuelta.yaml` or the
   machine config. Refuse to overwrite an existing file, matching the
   no-overwrite contract of `configinit.PlanProjectConfigWrite`.
5. Fail closed when the manifest yields no unambiguous safe script, naming the
   rejected candidates and suggesting `--script NAME`. Reuse the
   `MissingValueError` shape (`init.go:63`) used for ambiguous stacks.
6. Validate the rendered document through the same `testrunner` policy path
   before writing it. The generator must reject its own output rather than
   produce a file that fails at update time.
7. Print the next command (`vuelta project verify approve`, delivered by
   `01-08-26-app-verify-profile-02-project-local-promotion.md`) instead of editing
   any config.
8. Require `read_only: true` in `testrunner.checkService`. It is currently
   accepted and passed through but never enforced
   (`app/internal/testrunner/testrunner.go:529`), unlike `cap_drop` and
   `no-new-privileges`.
9. Restrict the command to stacks with a verify template; fail closed with a
   clear reason for stacks that have none yet.

## Definition Of Done

- [ ] Generated files for `dev/donutsvg` and `dev/iholpro` pass
      `testrunner.validateCompose` unchanged and are equivalent to the
      hand-written `dev/donutsvg/compose.verify.yml`.
- [ ] Runtime matches `engines.node` when declared and uses the documented
      `ResolveRuntime` fallback when absent.
- [ ] The image is always digest-pinned; an unreachable Docker or registry
      fails closed with an actionable message and writes nothing.
- [ ] The command writes no file other than `compose.verify.yml` and never
      overwrites an existing one.
- [ ] An ambiguous or unsafe script fails closed and names `--script NAME`.
- [ ] Resource limits live in exactly one constants block.
- [ ] `read_only: true` is enforced by the Compose validator; a service
      without it is rejected.
- [ ] `docker compose run --rm test`, `race`, `lint`, and `build` pass.

## Regression Tests

- Manifest with `engines.node` and manifest without it resolve to the expected
  runtime and image name.
- Digest resolution failure leaves no file on disk.
- Existing `compose.verify.yml` is never overwritten.
- Manifest whose only scripts are `dev`/`serve`/`start` fails closed.
- Multiple safe candidates without `--script` fail closed and list options.
- Rendered output round-trips through `validateCompose` for every supported
  package manager.
- A Compose service without `read_only: true` is rejected.

## Related

- Source idea (premise corrected on decomposition):
  `docs/ideas/app-verification-profile-autogeneration.md`
- Required companion, otherwise this unblocks nothing:
  `01-08-26-app-verify-profile-02-project-local-promotion.md`
- Resource limits replacement:
  `28-07-26-app-adaptive-scanner-memory-budget.md`
- Deferred digest lifecycle:
  `01-08-26-app-verify-profile-04-image-digest-staleness.md`

[Short summary](../short/01-08-26-app-verify-profile-01-generate-hardened-compose.md)
