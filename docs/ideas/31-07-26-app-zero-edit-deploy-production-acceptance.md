---
type: idea
status: draft
project: app
created: 2026-07-31
area:
  - deployment
  - production-acceptance
  - github-actions
  - ghcr
  - docker-compose
  - nginx
  - traefik
  - rollback
related_code:
  - app/.github/workflows/vuelta-release-engine.yml
  - app/cmd/vuelta
  - app/cmd/vuelta-gateway
  - app/internal/deploy
  - app/internal/gateway
  - app/deploy
related_docs:
  - docs/done/long/30-07-26-app-github-built-blue-green-deploy.md
  - docs/runbook-prod.md
source:
  kind: discussion
---

# Zero-edit deploy production acceptance

## Goal

Prove the zero-edit GitHub-built blue-green deployment path against a real
GitHub-hosted runner, GHCR and one controlled production service, including a
recorded rollback exercise, without changing the managed project's workflow,
Compose, Dockerfile, `.env`, Nginx or Traefik configuration.

## Context

The implementation task deliberately stopped before external acceptance. Its
unit, integration, race, lint and build checks pass, but the central release
workflow has not yet published a real candidate and the production Docker
adapter has not switched and rolled back real traffic.

Production environments include both Traefik and Nginx. `memteg` is a useful
Nginx discovery case, but its externally routed `bot` currently has no safe
health contract and must remain blocked rather than bypassing the gate. Start
with one eligible stateless service; use `memteg` only for read-only discovery
unless every externally routed service has a machine-verifiable health path.

## Safety constraints

- Begin with read-only inspection and `vuelta deploy plan PROJECT`.
- Do not read or print `.env`, tokens, registry credentials or application
  secrets; reference only configured variable names.
- Do not edit the selected project's repository, Nginx or Traefik to make the
  test pass.
- Do not change firewall, TLS, SSH, users or production databases.
- Use one explicitly selected low-risk project and a bounded maintenance
  window with its current immutable digest recorded before switching traffic.
- Stop on any ambiguous topology, migration change, missing health contract,
  insufficient resource preflight or unverified image identity.

## Implementation steps

1. Select an eligible stateless production project and record its current
   commit, immutable image digest, health route and proxy topology without
   reading environment values.
2. Install the reviewed Vuelta binary, digest-pinned gateway image, central
   release workflow and protected machine configuration according to
   `docs/runbook-prod.md`.
3. Run `vuelta deploy plan PROJECT`; preserve evidence that repository writes
   are `none` and compare the managed repository before/after discovery.
4. Dispatch the exact source SHA through the central workflow, verify its
   existing CI check suite, publish the commit-labelled GHCR image and record
   the resolved RepoDigest plus OCI source/revision labels.
5. Run one controlled `vuelta deploy PROJECT`, observe candidate health,
   gateway route switch, smoke check, drain and terminal `deployed` state.
6. Verify the public route and bounded Vuelta SQLite status without printing
   project logs or secrets.
7. Exercise `vuelta deploy rollback PROJECT`, verify the recorded previous
   digest is restored and confirm the public route remains healthy.
8. Run a second synchronization to prove the same commit is not rebuilt or
   redeployed, then capture safe evidence and any blockers in the completion
   record.
9. Run read-only discovery for one project using the other proxy type
   (Nginx or Traefik). Record unsupported topology as a blocker; do not weaken
   the health or ownership contract.

## Definition of done

- [ ] A real GitHub-hosted central workflow accepts the exact source SHA only
      after its existing CI checks complete successfully.
- [ ] GHCR contains the commit-labelled image and Vuelta deploys its verified
      immutable RepoDigest with matching OCI source/revision labels.
- [ ] The selected managed repository has no Vuelta-authored file or config
      changes before or after the acceptance run.
- [ ] Existing Nginx or Traefik configuration remains byte-for-byte unchanged.
- [ ] Resource preflight passes before the second slot starts.
- [ ] Candidate health and gateway route smoke checks pass before the old slot
      is stopped.
- [ ] Production status reaches terminal `deployed` with bounded SQLite
      events and no secrets or raw logs.
- [ ] Manual rollback restores the exact recorded previous digest and the
      public health route remains successful.
- [ ] Repeating sync for the same commit does not dispatch or deploy again.
- [ ] Read-only discovery is exercised for both Nginx and Traefik topologies;
      unsupported services remain blocked rather than bypassed.
- [ ] `docker compose run --rm test`, `race`, `lint` and `build` pass for the
      exact Vuelta revision installed for the acceptance run.

## Related

- Implementation: `docs/done/long/30-07-26-app-github-built-blue-green-deploy.md`
- Runbook: `docs/runbook-prod.md`

## Scope decision — SM-04.13, 2026-11-25

Withdrawn from the active Vuelta scope by [vulnerability focus](../product/architecture/vulnerability-focus.md). Vuelta now exposes scan/fix and configuration helpers. Project verification, scheduled updates, notifications and deployment belong to the consumer (maintenance-worker); deployment reference code is retained in `app/attic/`. Historical requirements below/above do not authorize rebuilding these features in Vuelta.
