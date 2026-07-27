# Resolve Real-World Runtime Constraints To Compatible Toolchains

**Commits:**
- app `d4a2671` — "fix: resolve compatible runtime constraints"

## What Changed

- Added bounded, side-effect-free parsing for Node semver, Python `requires-python`, and Poetry constraints, including exact/prefix versions, wildcards, comparator conjunctions, exclusions, caret, tilde, and Python compatible-release syntax.
- Selected the highest compatible embedded Node or Python runtime independently of supported-profile input order while retaining compatible digest-pinned operator override precedence.
- Added stable `constraint_invalid`, `constraint_unsupported_syntax`, and `no_compatible_runtime` partial-capability contracts with actionable override hints.
- Reported the normalized runtime constraint, selected runtime, and selection source in structured scan toolchain results without changing persisted snapshot identity.
- Added unit, permutation, override, scan-contract, corpus-contract, and negative fail-closed regressions for the three observed corpus constraints.
- Passed the full Docker test suite, race detector, and golangci-lint.

[Full plan](../long/27-07-26-app-scan-flexibility-02-runtime-constraint-compatibility.md)
