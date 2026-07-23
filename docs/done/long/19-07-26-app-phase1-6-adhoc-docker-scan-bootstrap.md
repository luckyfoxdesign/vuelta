---
type: done_long
status: done
project: app
created: 2026-07-19
area:
  - cli
  - containers
  - configuration
  - scanning
  - usability
related_code:
  - app/cmd/vuelta
  - app/internal/configinit
  - app/internal/dockerexec
  - app/internal/egress
  - app/internal/egressproxy
  - app/internal/scancontainer
  - app/internal/vulnscan
  - app/acceptance
  - app/egress
related_docs:
  - docs/done/long/16-07-26-app-docker-context-identity.md
  - docs/backlog/todo/19-07-26-app-phase1-2-adaptive-toolchain-resolution.md
  - docs/backlog/todo/17-07-26-app-phase1-3-self-contained-package-scanner-images.md
  - docs/runbook-local.md
source:
  kind: observation
---

**Commits:**
- app `5dea1a6` — "feat: bootstrap trusted Docker egress scans"

# Bootstrap trusted Docker and managed egress for adhoc scans

**Status:** done on 2026-07-23.
**Order:** фаза 1, шаг 6 — после resolver, scanner images и
`requirements.txt` package scan (шаги 2–5); фиксирует установленный CLI/runtime
contract перед миграцией config в шаге 7.

## Goal

A user with a working local Docker Engine can run a containerized adhoc scan
without hand-writing a temporary Vuelta config, extracting daemon identity by
hand, checking out the Vuelta source tree, or separately running
`docker compose up -d egress-proxy`.

The normal first-run workflow should be one explicit bootstrap/confirmation
followed by ordinary `vuelta scan --directory PATH` commands.

## Reproduction

Scanning a real Python project required all of the following manual work before
Trivy could start:

1. create a temporary config with `config init`;
2. probe the Docker Desktop user socket with an isolated Docker config;
3. copy daemon ID, version, OS, architecture, API version, and security options
   into YAML;
4. manually normalize Docker's `aarch64` value to Vuelta's `arm64` platform;
5. run the repository-local `docker compose up -d egress-proxy`;
6. remember to stop that proxy after the scan.

Each individual security boundary is justified, but their current composition
is not a usable installed-CLI workflow.

## Security Constraints

- Do not trust inherited `DOCKER_HOST`, `DOCKER_CONTEXT`, `DOCKER_CONFIG`, TLS,
  proxy, credential-helper, or registry environment.
- Do not read ambient Docker config or credential stores.
- The operator must review and explicitly approve the exact socket and daemon
  identity before it becomes trusted. Non-interactive bootstrap requires the
  socket and confirmation flags explicitly.
- Keep developer and production-worker daemon identities separate.
- Unexpected daemon identity or capability drift still fails closed.
- Only Vuelta-owned networks/containers may be created or cleaned up. Never
  stop or replace an externally owned proxy/container with a colliding name.
- Scanner containers retain non-root, read-only, capability-drop, bounded
  resource/output, and allowlisted-egress guarantees.

## Design

### Trusted endpoint onboarding

- Add an explicit command such as `vuelta environment bootstrap` (final name
  chosen with the CLI parser conventions) that:
  - accepts an explicit Unix socket, with reviewed safe suggestions for common
    Linux Engine and Docker Desktop macOS locations;
  - probes only that socket through the existing hardened Docker boundary;
  - normalizes equivalent daemon architecture names (`aarch64` → `arm64`,
    `x86_64` → `amd64`) before validation;
  - displays the exact non-secret identity/capability record;
  - atomically persists it to a protected Vuelta config after confirmation.
- `config init` should point directly to this flow when container execution is
  not configured; users should not edit daemon identity YAML manually.

### Vuelta-owned egress lifecycle

- Package the egress proxy as an exact-version, digest-pinned runtime asset
  available to the installed CLI. It must not depend on a source checkout or a
  repository-local Compose file.
- Before the first networked scanner stage, ensure an isolated Vuelta-owned
  network and proxy exist with the expected image, configuration, ownership
  labels, endpoint, and health.
- Reuse a healthy matching proxy across stages in one scan. Clean up resources
  created only for that invocation; retain explicitly configured persistent
  resources according to a documented policy.
- Reject name collisions, mismatched images/configuration, unexpected network
  attachments, or missing ownership labels instead of adopting them.
- A scan result must distinguish endpoint bootstrap, daemon attestation, proxy
  preparation, image pull, and scanner execution failures.

## Implementation Steps

1. Define the bootstrap command/JSON contract and protected atomic config
   update using `yaml.Node` so comments and unrelated settings survive.
2. Implement explicit-socket identity probing and platform normalization in a
   reusable typed boundary.
3. Build and publish/version the self-contained egress proxy asset for
   supported platforms; add its exact identity to Vuelta's owned runtime
   catalog.
4. Implement managed network/proxy ensure, health, ownership, reuse, and
   cleanup without relying on Compose.
5. Wire vulnerability and package scanners through the managed egress
   lifecycle and show actionable stage diagnostics.
6. Update `config init`, help, runbook, and real-engine acceptance coverage.

## Definition Of Done

- [x] On a clean supported machine with Docker Engine/Desktop running, one
  reviewed bootstrap command produces a valid trusted developer endpoint.
- [x] Subsequent containerized adhoc scans need no hand-edited config and no
  source checkout or manual Compose command.
- [x] `aarch64`/`arm64` and `x86_64`/`amd64` are normalized consistently across
  daemon attestation, image platform, and scanner requests.
- [x] Vuelta automatically prepares and safely cleans or reuses only its own
  egress resources.
- [x] Hostile ambient Docker settings and credential stores cannot change the
  selected endpoint, image source, proxy, or scanner request.
- [x] Daemon drift and egress ownership/configuration mismatch remain
  fail-closed with actionable diagnostics.
- [x] Installed static binaries pass the real-engine flow without
  `app/compose.yml` or other repository files.

## Regression Tests

- Docker Desktop user socket and Linux `/var/run/docker.sock` onboarding.
- Explicit socket accepted; inherited hostile Docker context ignored.
- Architecture aliases normalize to the same canonical platform.
- Confirmation denied, non-interactive arguments incomplete, daemon identity
  changes after bootstrap, and socket becomes unavailable.
- Existing healthy owned proxy reuse; stale owned proxy replacement; foreign
  name collision rejection; proxy health failure; cleanup after cancellation.
- Concurrent scans do not race proxy creation/removal or attach scanners to an
  unverified network.
- Real CLI from outside the Vuelta repository: bootstrap → vulnerability scan
  → package scan, with no Compose file available.

## Verification

- `docker compose run --rm test`
- `docker compose run --rm race`
- `docker compose run --rm lint`
- Real-engine acceptance: `TestRealEngineInstalledBootstrapAndAdhocScans`.

[Short summary](../short/19-07-26-app-phase1-6-adhoc-docker-scan-bootstrap.md)
