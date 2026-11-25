---
type: task
status: todo
project: app
created: 2026-07-28
area:
  - scanning
  - reliability
  - resources
  - containers
  - concurrency
related_code:
  - app/internal/config
  - app/internal/dockerexec
  - app/internal/ecosystem/capabilities.go
  - app/internal/ecosystems/adapters.go
  - app/internal/updater/updater.go
  - app/internal/scancontainer
  - app/internal/runlease
  - app/cmd/vuelta/scan.go
  - app/config.example.yaml
related_docs:
  - docs/done/long/28-07-26-app-pnpm-candidate-scan-timeout.md
  - docs/done/long/28-07-26-app-scan-timeout-leaves-docker-egress-orphans.md
source:
  kind: discussion
---

# Add A Daemon-Aware Scanner Memory Budget

**Status:** deferred, not started
**Last checked:** 2026-07-29

## Current scope — SM-04.13, 2026-11-25

This task remains relevant for vulnerability scanning and `fix`. Prior package-candidate,
snapshot/update-dry-run and verification-profile matrix requirements are superseded.
Use `scan --read-only --json` and fresh isolated repair inputs via the retained
`app/scripts/real-engine-acceptance.sh` (no matrix argument). Preserve native Linux
Engine coverage, endpoint identity, resource cleanup and daemon-aware memory limits.
Ubuntu amd64 read-only acceptance passed in SM-04.1; native arm64 and broader repair/resource
coverage remain separate requirements. Do not restore scheduler/history/update orchestration.

## Goal

Replace exact per-scanner memory values with a machine-authoritative resource
budget that adapts to the Docker daemon's capacity, remains safe across
concurrent Vuelta processes, and reports memory pressure distinctly from
timeouts and package-manager failures.

## Context

The pinned `gperdomor-oss-pnpm-workspace` case showed that a 1 GiB hard limit
can leave Node in severe garbage-collection pressure while a 2 GiB limit lets
the same `pnpm outdated` command finish in about 30 seconds. A fixed 2 GiB
pnpm limit is an appropriate immediate correction, but it is not a complete
machine resource policy.

Using a percentage of Docker's total memory as the only rule would be
misleading:

- daemon total memory is not the same as currently free memory;
- `--memory` is a hard ceiling, not a reservation;
- unrelated containers may already consume most daemon memory;
- multiple Vuelta processes could each independently claim the same
  percentage;
- lockfile size alone cannot predict registry metadata volume or the package
  manager's peak working set.

The resource decision must remain machine-owned. Repository files and
package-manager configuration must not be able to increase scanner memory,
parallelism, or the global Vuelta budget.

## Decision

Defer implementation until fixed, reviewed per-manager limits prove
insufficient in additional real-world cases. The immediate pnpm correction is
already complete: pnpm scanners have a 2 GiB hard limit and an owned two-minute
deadline, and the pinned `gperdomor-oss-pnpm-workspace` case completes in about
30 seconds.

An adaptive policy is not currently justified by the observed failure. It
would introduce a new cross-process allocation protocol, stale-allocation
recovery, daemon-capacity policy, headroom accounting and additional failure
classification. Those mechanisms have enough concurrency and lifecycle edge
cases that they should be implemented only when evidence shows the simpler
bounded manager profiles are no longer adequate.

## Implementation Steps

1. Extend the hardened Docker capability probe to return the daemon's total
   memory as bounded numeric runtime capacity. Keep capacity separate from the
   persisted daemon identity so an intentional Docker Desktop memory change
   does not masquerade as an identity failure.
2. Replace exact adapter memory with reviewed minimum and preferred memory
   requirements. Keep a conservative default for adapters without an explicit
   profile.
3. Add machine configuration for an absolute scanner-memory maximum, a
   daemon-memory percentage ceiling, reserved daemon headroom, and maximum
   concurrent scanners. Validate it before any container is created and
   document safe defaults in `config.example.yaml`.
4. Compute one effective per-scanner ceiling from the manager profile and
   machine budget. Treat the daemon percentage as a ceiling, not a target. If
   the safe result is below the manager minimum, fail before execution with
   structured `insufficient_scanner_memory`.
5. Coordinate allocations across concurrent Vuelta processes so their
   combined declared scanner ceilings cannot exceed the global Vuelta budget.
   Make allocations invocation-owned, lock-protected, bounded in lifetime and
   recoverable after abrupt parent exit without touching unrelated Docker
   workloads.
6. Inspect the final container state before owned cleanup. Distinguish Docker
   OOM termination as `package_scan_oom` from `package_scan_timeout` and
   `package_manager_failure`, while keeping diagnostics bounded and sanitized.
7. Record safe resource diagnostics such as manager, effective hard limit and
   policy source. Collect peak use only if it can be done through a bounded
   trusted interface; correctness must not depend on racy `docker stats`
   polling.
8. Add unit, integration and real-engine coverage for capacity calculation,
   low-memory rejection, concurrent allocations, stale allocation recovery,
   OOM classification, cleanup and a subsequent successful scan.

## Definition Of Done

- [ ] Scanner memory is derived from reviewed manager requirements and
      machine-owned limits, not project input.
- [ ] The effective limit never exceeds the configured absolute maximum or
      daemon-memory percentage ceiling.
- [ ] Configured daemon headroom remains outside the Vuelta allocation budget.
- [ ] Concurrent Vuelta processes cannot collectively allocate more than the
      global scanner budget.
- [ ] Insufficient safe capacity fails before container creation with
      `insufficient_scanner_memory` and an actionable bounded diagnostic.
- [ ] Docker OOM termination returns `package_scan_oom`; deadline expiry
      remains `package_scan_timeout`.
- [ ] Allocation and container cleanup target only exact Vuelta-owned
      resources and recover safely after cancellation or parent death.
- [ ] `gperdomor-oss-pnpm-workspace` remains bounded in both repeated passes.
- [ ] Egress policy, lifecycle-script policy and output bounds are unchanged.

## Related

- Immediate pnpm correction:
  `docs/done/long/28-07-26-app-pnpm-candidate-scan-timeout.md`
- Cleanup guardian:
  `docs/done/long/28-07-26-app-scan-timeout-leaves-docker-egress-orphans.md`
