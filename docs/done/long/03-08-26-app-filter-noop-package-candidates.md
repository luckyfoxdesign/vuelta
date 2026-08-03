**Commits:**
- app `48f5f9d` — "fix: filter no-op package candidates"

---
type: task
status: todo
project: app
created: 2026-08-03
area:
  - dependency-updates
  - scanner
  - update-policy
related_code:
  - app/internal/ecosystems/decode.go
  - app/internal/updatepolicy/policy.go
  - app/internal/updatesnapshot/snapshot.go
  - app/cmd/vuelta/scan.go
source:
  kind: observation
---

# Filter no-op package update candidates

**Status:** done
**Last checked:** 2026-08-04

## Goal

Never publish or execute a package candidate whose normalized current and
target versions are equal.

## Context

The real `donutsvg` scan returned `canvg 4.0.3 -> 4.0.3` as an available,
deferred candidate with `unknown_version_change`. `update local --dry-run`
then ran the package manager and reported changes to package files despite the
absence of a version transition.

This makes clean projects look updateable, creates noisy snapshots, and can
rewrite manifests or locks without an actual dependency update.

## Implementation Steps

1. Normalize ecosystem versions before candidate classification.
2. Drop equal current/target pairs at the earliest shared decoding boundary.
3. Add a defensive equality check before policy evaluation and mutation.
4. Make a scan with only no-op results report `clean` and avoid publishing an
   update snapshot.
5. Cover npm output, semver normalization, and mixed real/no-op candidates.

## Definition Of Done

- [x] `current == target` never appears in scan results or snapshots.
- [x] No-op input cannot reach `unknown_version_change` policy handling.
- [x] A no-op-only scan does not invoke an updater or rewrite package files.
- [x] Real candidates in the same scanner response are preserved.
- [x] Docker test, race, and lint checks pass.

## Related

- Related task: `docs/backlog/todo/03-08-26-app-real-project-local-update-cli-only.md`

## Resolution

Added shared bounded version normalization and equality checks for candidate
versions. Package decoders now remove no-op candidates after manager-specific
current-version enrichment, while the scan policy, snapshot validation, and
mutation planner independently fail closed if such a candidate reaches them.

Regression coverage reproduces the original npm `4.0.3 -> 4.0.3` result,
checks normalized semantic versions such as `v4.0.3 -> 4.0.3`, preserves real
updates in mixed scanner output, and proves that a no-op-only scan remains
`clean`, creates no snapshot, and leaves package files unchanged. Docker test,
race, and lint completed successfully.

[Short summary](../short/03-08-26-app-filter-noop-package-candidates.md)
