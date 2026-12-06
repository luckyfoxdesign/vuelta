---
type: done_long
status: done
project: app
created: 2026-11-30
area:
  - security
  - scanner
related_code:
  - app/internal/config/config.go
  - app/internal/containertrust/
  - app/internal/scancontainer/scancontainer.go
  - app/internal/vulnscan/vulnscan.go
  - app/internal/updater/updater.go
---

**Commits:**
- app `99e2c7b` — "fix: propagate explicit machine CA trust into isolated containers"
- app `3a36bf0` — "Merge pull request #1 from luckyfoxdesign/fix/machine-ca-trust"

# Preserve TLS verification behind an explicitly trusted machine proxy CA

**Status:** done — source PR #1 merged; cloud DB acquisition verified by the worker
**Last checked:** 2026-12-06

## Goal

Allow a machine operator to add a public proxy CA to isolated Trivy and Node
repair/discovery containers while retaining certificate verification, system
roots, image pins and the existing registry allowlist.

## Context

SM-06d's cloud probe on accepted source 36ef129 returned scan exit 6, a present
bootstrap CA and TLS verification as its only diagnostic signal. No digest,
authorization, artifact or transport signal fired. Node build-image bootstrap
already trusts the operator CA, but the isolated scanner does not receive it.
No proxy notes or credentials are needed to address this failure.

An isolated restrictive-umask regression also reproduced a public CA mount
becoming unreadable to the non-root container. Temporary public files now receive
their explicit read-only mode after creation; no private material is widened.

The remote default branch predates the accepted scanner. This fix is based on
36ef129 and targets its published `task/scanner-database-cache-evidence` branch;
changing repository defaults or merging unrelated historical stages is excluded.

## Non-goals

No TLS bypass, new scanner image, arbitrary host environment forwarding,
project-controlled trust, host socket mount, DB import or registry credential.
No deploy, application source changes or declaration of the live fix cycle done.

## Invariants

- Trust is opt-in through machine `update.egress.ca_certificate_file`; unset
  preserves existing behavior. Project schema rejects this authority.
- Only an absolute clean regular `.crt` file, without symlink traversal or
  group/world write permission, may supply a bounded public-CA-only PEM bundle.
  Private-key blocks, malformed/non-CA data and credential-shaped paths fail closed.
- Scanner input remains restricted to `/project`; machine CA uses a separate
  read-only layer outside that tree, without host mounts or changes to system roots.
- Mutable repair receives only a protected temporary copy of the validated
  public certificate as one read-only mount, removed after invocation.
- Trivy and Node use explicit additional trust; TLS verification, non-root,
  read-only root, capabilities/resource limits, image pins and managed egress remain.
- No real certificate bytes, environment credentials or raw proxy diagnostics
  enter logs, public evidence or this contract. Test signing keys stay in memory.

## Change Budget

At most 6 production/config files, 5 test/fixture files, 3 docs/maps, 0 new
dependencies/services. One focused public-CA boundary helper is allowed because
three execution paths require the same admission and transport tests.

## Verification

```bash
docker compose --env-file /dev/null run --rm test
docker compose --env-file /dev/null run --rm lint
docker compose --env-file /dev/null run --rm race go test -race ./internal/containertrust ./internal/config ./internal/scancontainer ./internal/vulnscan ./internal/updater
docker compose --env-file /dev/null run --rm build
```

Local Docker exhausted its network address pools. The local command equivalent
uses an external existing Go cache and `network_mode: none` for verification
containers through `/tmp/vuelta-ca-local.yml`; no foreign resources are removed.
Native contract CI must run on exact source, stamp/build the Linux binary and
pass scan/fix acceptance before a new binary can replace the worker pin.

## Done When

- [x] Public-only admission rejects unsafe paths, symlinks, permissions, private
  blocks and malformed data; project cannot provide trust authority.
- [x] Scanner layer and repair/discovery transport preserve the isolation and
  system-root baseline, with temporary CA cleanup and no CA output.
- [x] Controlled TLS fails without the explicit CA and succeeds with normal
  certificate verification after admission.
- [x] All local gates and exact-source native contract CI pass; reviewed Linux
  binary/checksum/build identity are available for explicit worker adoption.
- [x] One evidence-only review records the final snapshot; diff fits the budget.
- [x] Live cloud DB acquisition is verified after explicit accepted-binary
  adoption; synthetic TLS tests are not represented as cloud acceptance.

## Verification Evidence — 2026-11-30

Source snapshot `99e2c7b6f70f9b6e2a97e57fdd685df9fa8e5b55`:
full Docker Go tests, build, golangci-lint and focused race tests all exit 0.
The local network/cache override is described above; no foreign Docker cleanup.
Exact-source push contract run and PR contract run both concluded success;
tracked-fixture read-only scan, repair and real-engine package/image acceptance
passed. The downloaded native Linux/amd64 artifact independently reports that
source revision and `vcs.modified=false`; SHA256 matches the native checksum.
Native references and binary identity are kept in the private consumer evidence.
The source PR remained draft pending owner merge approval; merged 2026-12-06 (see below).

### Source Review — one pass

Intervention decision: no evidenced contract violation requires intervention.
Result: `NO_BLOCKING_FINDINGS` for the final source snapshot above. Admission,
project/machine separation, isolated CA transport, trust defaults, non-root
permissions/cleanup and unchanged dependency/image policy were checked against
the frozen defect contract and passing executable evidence. No code changed
in this pass. Review count for this source defect: 1. This does not count as
SM-06d's final review and does not establish live cloud DB success.

## Cloud Acceptance Evidence — 2026-12-06

Recorded from the worker's completed task
`maintenance-worker-workspace/docs/done/long/03-12-26-app-04-routine-scanner-ca-adoption.md`:

- Explicit adoption: worker PR #8 (merge `ac69885`) pins the Linux/amd64 binary
  built from `99e2c7b`, mirrored in the worker prerelease `scanner-vuelta-99e2c7b`;
  the mirror SHA-256 matches the pinned checksum.
- With the CA in place, the first cloud probe no longer reported `tls_certificate`.
  The remaining failure was the routine environment's domain allowlist
  (`pkg-containers.githubusercontent.com`), fixed by the owner in the environment UI.
- Repeat cloud probe: `scan_exit=5`. The Trivy DB was downloaded and the scan
  finished with findings. This is the cloud acceptance; synthetic TLS tests stay
  separate evidence.
- Not covered here: unclassified `Bad Gateway` without a numeric code is reported as
  `invalid_database` without retry. It is a separate minor vuelta defect.
- Adopting the newer binary with the toolchain fixes (`32f5440`, `c579081`) is
  tracked by worker task `03-12-26-app-04c-routine-vuelta-toolchain-adoption`,
  not by this task.

## Source PR — 2026-12-06

Owner approved the merge. PR #1 (`fix/machine-ca-trust` → `task/scanner-database-cache-evidence`)
was merged with `--match-head-commit 99e2c7b`; merge commit `3a36bf0`. Checks on the head
were green. The `Bad Gateway` classification defect is filed as
`docs/backlog/bugs/06-12-26-app-trivy-db-bad-gateway-unclassified.md`.

[Short summary](../short/30-11-26-app-machine-ca-container-trust.md)
