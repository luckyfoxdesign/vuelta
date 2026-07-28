---
type: done_long
status: done
project: app
created: 2026-07-28
area:
  - cli
  - scan
  - docker
  - egress
related_code:
  - app/cmd/vuelta/cleanup_guardian.go
  - app/internal/scancontainer/scancontainer.go
  - app/internal/egress/egress.go
  - app/internal/runlease/
  - app/internal/corpus/runner.go
related_docs:
  - docs/done/short/28-07-26-app-trivy-db-volume-ownership-not-applied.md
source:
  kind: observation
---

**Commits:**
- app `923f653` — "fix: reclaim scan resources after parent exit"

# External Scan Timeout Leaves Scanner Containers And Managed Egress Resources Running

**Status:** done
**Last checked:** 2026-07-28

## Goal

When `vuelta scan` is terminated by an external timeout or its parent process
dies, Vuelta-owned scanner containers and per-invocation managed egress
resources should be stopped and removed without touching persistent configured
egress resources.

## Context

Observed while rerunning the real-world corpus harness. A case exceeded the
harness's five-minute timeout, which terminated the Vuelta process before its
Go `defer` cleanup ran. Docker resources created by the interrupted invocation
continued running afterward:

- opaque `vuelta-scan-*` scanner containers;
- `vuelta-managed-egress-proxy-*` fallback proxy containers;
- matching `vuelta-managed-egress-*` internal networks.

Later scans detected those names or attachments and fell back to another
isolated managed egress session. This can accumulate more resources and can
change the visible scanner failure from the underlying error to
`category=policy`.

The persistent configured `vuelta-cli-egress-proxy` container and
`vuelta-cli-update-egress` network are expected to remain and must not be
removed by recovery.

## Reproduction

1. Start a scan that creates a scanner container and a fallback managed egress
   session.
2. Terminate the Vuelta process externally while Docker `start -a` is still
   waiting for the scanner.
3. Confirm the `vuelta-scan-*` container remains running.
4. Confirm the matching fallback proxy container and internal network also
   remain after the process exits.

## Definition Of Done

- [x] An externally timed-out scan does not leave its scanner container
      running indefinitely.
- [x] Per-invocation fallback proxy containers and networks are reclaimed
      safely after abnormal termination.
- [x] Recovery targets only resources with the exact Vuelta ownership and
      contract labels; persistent configured egress is preserved.
- [x] Regression coverage exercises forced parent cancellation/termination,
      not only ordinary context cancellation where deferred cleanup still runs.
- [x] A subsequent scan does not report occupied managed-egress names because
      of resources left by the interrupted invocation.

## Implementation

- Scanner containers, input images, fallback proxies, and fallback networks
  carry exact owner, lifecycle-contract, invocation, and resource labels.
- A detached cleanup guardian watches a parent-owned pipe. A forced parent
  exit closes the pipe and triggers bounded label-scoped Docker cleanup.
- Managed egress recovery runs under the existing lifecycle lock before name
  collision checks. This removes labeled scanner attachments left by a dead
  invocation while preserving configured persistent egress without an
  invocation label.
- Regression coverage kills a real parent test process and verifies that its
  detached guardian observes the abnormal exit. Separate Docker-boundary tests
  verify exact filters and persistent-resource preservation.

---
[Short summary](../short/28-07-26-app-scan-timeout-leaves-docker-egress-orphans.md)
