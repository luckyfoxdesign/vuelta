**Commits:**
- app `24d004c` — "feat: centralize Python runtime support"

---
type: task
status: wip
project: app
created: 2026-07-29
area:
  - compatibility
  - scanning
  - toolchains
  - python
related_code:
  - app/internal/ecosystem/version.go
  - app/internal/ecosystems/adapters.go
  - app/internal/toolchain/defaults.go
  - app/internal/toolchain/toolchain_test.go
  - app/acceptance
  - app/scanner-images
related_docs:
  - docs/product/architecture/ecosystem-adapters.md
  - docs/runbook-local.md
  - docs/done/long/19-07-26-app-phase1-2-adaptive-toolchain-resolution.md
  - docs/done/long/27-07-26-app-scan-flexibility-02-runtime-constraint-compatibility.md
source:
  kind: discussion
---

# Expand And Centralize Python Runtime Support

**Status:** implementation complete, awaiting task closure
**Last checked:** 2026-07-29

## Goal

Support every reviewed, non-EOL CPython minor compatible with Vuelta's pinned
Python package-manager scanners, including the currently missing Python 3.10
and 3.14 profiles, and make a future minor-version addition a single
declarative catalog change with automatically derived validation and tests.

## Context

The embedded Python runtime set is currently fixed to 3.11, 3.12 and 3.13.
That set is repeated in both the shared mutable Python toolchain path and the
scan-only `requirements` adapter, while tests and documentation repeat their
own copies. The duplication makes omissions easy and does not express why a
runtime is supported.

As of 2026-07-29, upstream CPython still classifies 3.10 as security-supported
until October 2026 and classifies 3.14 as a stable bugfix release. The official
Python image publishes compatible slim images, and uv lists 3.10 through 3.14
as Tier 1. Vuelta nevertheless rejects project constraints that intersect only
3.10 or 3.14 before a scanner container is built.

Supporting a runtime must remain a reviewed release decision. Vuelta must not
query an upstream lifecycle service at scan time, accept an arbitrary
project-requested base image, or silently expand its execution matrix from
network data. Embedded policy, pinned tool versions, hardened container
execution and deterministic snapshot identity remain authoritative.

## Design

Introduce one embedded runtime policy per stack. For Python it records:

- the ordered supported minor families;
- the fallback used when a project has no runtime constraint;
- enough reviewed lifecycle context to make additions and removals explicit;
- the base-image family construction owned by trusted adapter code.

All Python adapters, compatibility errors, profile validation, documentation
and table-driven tests consume that policy instead of declaring independent
version slices. Tests enumerate the catalog and assert that every advertised
runtime resolves for Poetry, uv, pip-tools and requirements scanning.

The catalog stays static and versioned with the binary. Adding a future Python
minor should normally require one policy entry, compatibility verification for
the pinned tools and any intentional fallback decision; it must not require
editing every adapter or copying version literals into multiple tests.

## Implementation Steps

1. Add a single immutable Python runtime policy and route both
   `pythonToolchain` and the scan-only requirements adapter through it. Keep
   the generic constraint parser independent of product lifecycle policy.
2. Add Python 3.10 and 3.14 to the reviewed policy after verifying that the
   pinned Poetry, uv, pip-tools, pip and scanner helper versions build and
   execute on both `linux/amd64` and `linux/arm64`.
3. Preserve Python 3.12 as the no-constraint fallback unless compatibility
   evidence justifies a deliberate migration. Do not change fallback merely
   because a newer supported profile exists.
4. Derive unit test matrices and supported-runtime diagnostics from the
   authoritative policy. Cover exact constraints, bounded ranges, exclusions,
   highest-compatible selection and the empty-constraint fallback at both
   edges of the expanded set.
5. Add real-engine coverage for the new 3.10 and 3.14 boundary profiles across
   Poetry, uv, pip-tools and requirements without weakening scanner
   hardening, input allowlists, egress policy or cleanup assertions.
6. Document the support policy, current matrix, fallback and removal rule in
   the ecosystem architecture and local runbook. Record Python 3.10's planned
   upstream EOL so removal becomes an explicit reviewed catalog change.
7. Add a maintainer check that fails when adapter/runtime documentation or
   generated test cases drift from the embedded policy. If implementation
   begins after Python 3.10 reaches EOL, re-evaluate it under the documented
   policy instead of adding an already unsupported default.

## Definition Of Done

- [x] Compatible Python 3.10-only and 3.14-only projects select embedded
      profiles instead of returning `no_compatible_runtime`.
- [x] Poetry, uv, pip-tools and requirements scanners build and complete their
      reviewed candidate scan on both supported Docker platforms for each new
      boundary runtime.
- [x] One authoritative embedded value defines the supported Python runtime
      families and the no-constraint fallback.
- [x] No production adapter contains a private copy of the Python supported
      runtime list.
- [x] Runtime diagnostics, unit matrices and documentation cannot silently
      omit a catalog entry.
- [x] Adding the next compatible CPython minor normally requires one catalog
      entry plus compatibility evidence, not edits across every adapter.
- [x] Runtime support is never expanded from project input or live network
      lifecycle data.
- [x] Snapshot identity, exact manager/scanner versions, container hardening,
      fail-open scan behavior and fail-closed update behavior are unchanged.
- [x] Python 3.12 remains the fallback unless a separately justified fallback
      migration is included and tested.

## Regression Tests

- Catalog-driven resolver tests cover all supported Python minors in shuffled
  order and select the highest compatible profile deterministically.
- Exact `3.10.*` and `3.14.*` constraints resolve to their matching families.
- Ranges spanning the complete matrix select the newest compatible family;
  upper bounds and exclusions still prevent incompatible selection.
- Empty constraints resolve to the declared fallback for all four Python
  adapters.
- Unsupported and post-EOL-only constraints retain bounded,
  machine-readable `no_compatible_runtime` diagnostics.
- Real-engine tests verify scanner image build, structured output, cleanup and
  repeat-cache behavior for the added boundary profiles.

## Implementation Notes

- Added one defensive embedded Python runtime policy for 3.10 through 3.14,
  including reviewed lifecycle context and the explicit 3.12 fallback.
- Poetry, uv, pip-tools and requirements now derive runtime resolution and
  trusted base-image construction from that policy.
- Catalog-driven unit tests cover every runtime and all four adapters on both
  platforms. The acceptance matrix contract derives its boundary expectations
  from the same catalog.
- Added Python 3.10 and 3.14 boundary fixtures. Scanner images built and their
  candidate commands completed for both `linux/amd64` and `linux/arm64`; the
  production real-engine matrix passed on Docker Desktop arm64.
- `scripts/sync-python-runtime-policy.py` fails on policy/documentation drift
  and can regenerate the architecture and runbook tables with `--write`.
- Full Docker test suite, race detector and golangci-lint completed
  successfully.

## Related

- CPython lifecycle:
  `https://devguide.python.org/versions/`
- uv Python support policy:
  `https://docs.astral.sh/uv/reference/policies/python/`
- Existing adaptive toolchains:
  `docs/done/long/19-07-26-app-phase1-2-adaptive-toolchain-resolution.md`
- Runtime constraint compatibility:
  `docs/done/long/27-07-26-app-scan-flexibility-02-runtime-constraint-compatibility.md`

[Short summary](../short/29-07-26-app-expand-and-centralize-python-runtime-support.md)
