---
type: done_long
status: done
project: app
created: 2026-07-23
area:
  - cli
  - onboarding
  - ux
  - testing
  - containers
related_code:
  - app/README.md
  - app/Makefile
  - app/compose.yml
  - app/cmd/vuelta
  - app/internal/configinit
  - app/internal/egress
related_docs:
  - docs/product/architecture/app-boundaries-and-trust-model.md
  - docs/done/long/19-07-26-app-phase1-6-adhoc-docker-scan-bootstrap.md
source:
  kind: observation
---

**Commits:**
- app `f94e608` — "fix: simplify local CLI onboarding"

# Make the local Vuelta CLI flow reproducible for a first-time user

**Status:** done

## Goal

A first-time developer on macOS must be able to build or locate the Vuelta
binary, initialize configuration, trust Docker Desktop, validate the config,
and scan an explicit local npm or Python project by following terminal
instructions and Vuelta's own help/output.

The flow must not require reading implementation code, manually editing YAML,
inspecting or deleting Docker resources directly, or knowing Vuelta's internal
ownership labels.

## Observed User Flow

The following CLI-only smoke was attempted from a development checkout:

```bash
make build-mac
bin/vuelta-darwin-arm64 config init
bin/vuelta-darwin-arm64 environment bootstrap --socket /absolute/docker.sock
bin/vuelta-darwin-arm64 config validate
bin/vuelta-darwin-arm64 scan --directory /path/to/project --only packages
```

Observed gaps:

1. `vuelta` is not installed, and the README's development build section does
   not tell the user which generated binary to run or how to install it.
2. `config init`, the printed Docker bootstrap command, and `config validate`
   work once the binary path and alternate config path are known.
3. The first scan can fail when `vuelta-update-egress` already exists as a
   Compose-owned network:

   ```text
   network "vuelta-update-egress" exists but is not the expected
   Vuelta-owned internal network
   ```

4. The hint asks the user to inspect Vuelta-owned proxy/network diagnostics,
   but exposes no concrete Vuelta CLI command that performs that diagnosis or
   explains a safe recovery.
5. Manually changing `update.egress` names makes the scan work, but that is an
   implementation-aware workaround and must not be the documented beginner
   path.

## Implementation Steps

1. Add a short, copy-pasteable local Quick Start that starts from a fresh
   checkout, identifies the generated macOS binary path, and reaches the first
   read-only scan.
2. Make every successful onboarding command print the next useful Vuelta CLI
   command with the selected config path preserved.
3. Detect egress network/proxy name conflicts before scanner startup and
   return an actionable user-level explanation.
4. Provide a safe CLI-level resolution: either avoid the development Compose
   name collision by construction or expose a read-only diagnostic/configure
   command that completes the setup without manual YAML edits.
5. Preserve the fail-closed ownership contract. Never adopt, relabel, stop,
   or delete a foreign/Compose-owned Docker network or container.
6. Add an end-to-end CLI smoke covering:
   - a clean Docker environment;
   - an existing valid Vuelta-owned egress environment;
   - a conflicting Compose-owned network/container;
   - one requirements scan-only project;
   - one npm project.
7. Re-run the documented commands as a user. Do not use direct Docker
   inspection/removal or manual config edits to make the acceptance pass.

## Definition Of Done

- [x] README contains a first-time local Quick Start with the exact generated
  binary path and a complete `config init → environment bootstrap → config
  validate → scan --directory` sequence.
- [x] A user can complete that sequence without manually editing config YAML.
- [x] A conflicting egress network/proxy produces a concrete, safe next
  command or is avoided automatically.
- [x] The CLI never mutates or removes Docker resources that fail Vuelta's
  ownership/contract checks.
- [x] Automated tests cover both successful onboarding and the conflicting
  Compose-owned resource case.
- [x] A final manual CLI-only smoke succeeds for one npm and one
  requirements.txt project on Docker Desktop macOS.

## Verification

- `docker compose run --rm test`
- `docker compose run --rm race`
- `docker compose run --rm lint`
- real-engine acceptance suite compiled with the `realengine` build tag
- macOS arm64 CLI-only smoke:
  - requirements: `flask 0.5 -> 3.1.3`, explicitly reported as read-only
    `scan_only`;
  - npm: `lodash 4.17.20 -> 4.17.23`, reported as `ready`;
  - default human output is a compact package table and result summary;
    `--verbose` restores stages, selected inputs, warnings, and error details;
  - a stopped Compose-labelled proxy name conflict was left untouched while
    the scan succeeded through isolated invocation resources;
  - no Vuelta-owned egress container or network remained after the scan.

## Non-Goals

- Installing package updates or running `update`.
- Packaging Vuelta for Homebrew or another distribution channel.
- Weakening Docker endpoint identity, egress isolation, or ownership checks.
- Cleaning unrelated user Docker resources.

[Short summary](../short/23-07-26-app-cli-only-local-onboarding-and-egress-diagnostics.md)
