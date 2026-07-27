**Commits:**
- app `d4a2671` — "fix: resolve compatible runtime constraints"

---
type: task
status: todo
project: app
created: 2026-07-27
area:
  - scanning
  - toolchain
  - ecosystems
related_code:
  - app/cmd/vuelta/scan.go
  - app/cmd/vuelta/scan_test.go
  - app/internal/corpus/report.go
  - app/internal/corpus/report_test.go
  - app/internal/ecosystem/version.go
  - app/internal/ecosystem/version_test.go
  - app/internal/toolchain/defaults.go
  - app/internal/toolchain/toolchain.go
  - app/internal/toolchain/toolchain_test.go
  - app/internal/ecosystems/adapters.go
related_docs:
  - docs/product/architecture/ecosystem-adapters.md
  - docs/product/architecture/stack-resolution.md
source:
  kind: observation
---

# 2. Resolve Real-World Runtime Constraints To Compatible Toolchains

**Order:** 2 of 7.

**Depends on:** evaluate corpus results after
`27-07-26-app-scan-flexibility-01-corpus-result-contracts`.

## Goal

Select a deterministic supported Node or Python toolchain whenever the
project's valid runtime constraint intersects the embedded supported runtime
set.

## Context

The corpus rejected valid real-world constraints:

- exact Node `24.7.0` did not select the embedded Node 24 profile;
- Node `>=18.0.0` did not select a compatible 20, 22 or 24 profile;
- Poetry/Python `^3.9` did not select a compatible 3.11, 3.12 or 3.13 profile.

The project constraints are not evidence that the projects are broken.
Resolution currently recognizes too narrow a syntax and turns compatible
ranges into capability loss.

## Implementation Steps

1. Specify the bounded constraint grammar accepted for Node semver,
   Python `requires-python` and Poetry constraints. Reject unions or syntax
   that cannot be evaluated safely and deterministically with an actionable
   typed reason.
2. Normalize exact patch/minor versions to compatibility checks against
   embedded major or major/minor profiles without pretending the container has
   an exact runtime it does not provide.
3. Evaluate the complete supported runtime set against the constraint and pick
   the highest compatible embedded runtime deterministically, unless an exact
   approved operator profile takes precedence.
4. Distinguish `constraint_invalid`, `constraint_unsupported_syntax` and
   `no_compatible_runtime` from toolchain build or execution errors.
5. Preserve fail-closed behavior for update execution: the selected runtime
   must actually satisfy the parsed constraint before project input reaches a
   scanner container.
6. Return the parsed constraint, selected runtime and selection source in the
   structured scan toolchain result.

## Definition Of Done

- [x] Node `24.7.0` selects a compatible Node 24 embedded profile.
- [x] Node `>=18.0.0` selects the highest compatible supported profile.
- [x] Python/Poetry `^3.9` selects the highest compatible supported Python
      profile.
- [x] Upper bounds, exclusions and incompatible exact versions are honored.
- [x] Unsupported syntax returns a typed partial capability result with a
      precise override hint, not a generic process failure.
- [x] Operator overrides retain documented precedence and digest pinning.
- [x] No project-supplied executable, package manager or config hook runs while
      resolving constraints.

## Regression Tests

- Table tests cover exact, patch, caret, tilde, comparator ranges, bounded
  ranges, incompatible upper bounds, malformed values and whitespace.
- Tests permute the supported-runtime input order and assert deterministic
  selection.
- Toolchain integration fixtures reproduce the three corpus constraints.
- Negative tests prove the resolver never silently selects a runtime outside
  the project constraint.

## Traceability

`node-express-mongoose`, `tsx`, `codegraph` corpus failures → semantic
constraint intersection → deterministic compatible embedded toolchain.

## Completion Verification

- `docker compose run --rm test`
- `docker compose run --rm race`
- `docker compose run --rm lint`

[Short summary](../short/27-07-26-app-scan-flexibility-02-runtime-constraint-compatibility.md)
