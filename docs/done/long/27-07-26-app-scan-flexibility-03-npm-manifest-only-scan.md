**Commits:**
- app `88c292e` — "fix: support npm manifest-only scans"

---
type: task
status: todo
project: app
created: 2026-07-27
area:
  - scanning
  - node
  - fail-open
related_code:
  - app/internal/configinit/init.go
  - app/internal/scanner
  - app/internal/scaninput
  - app/internal/ecosystems/adapters.go
  - app/internal/updater
  - app/acceptance/corpus.example.yaml
source:
  kind: observation
---

# 3. Support Read-Only Npm Scans Without A Lockfile

**Order:** 3 of 7.

**Depends on:** `27-07-26-app-scan-flexibility-01-corpus-result-contracts` for
the expected partial verdict.

## Goal

Treat a root `package.json` without a lockfile as a valid read-only Node/npm
scan target and return every capability that can be provided safely, while
keeping mutation and lock-dependent operations unavailable.

## Context

The pinned Express manifest-only case currently fails preflight with exit `1`
because adhoc discovery requires exactly one regular manifest/lock pair. The
project shape is valid npm; it is only insufficient for lockfile-based update
or reproducible dependency analysis. The stable corpus already declares an
expected partial contract for this case.

## Implementation Steps

1. Separate project detection requirements from mutation requirements:
   `package.json` is sufficient to detect Node/npm, while a supported lockfile
   remains mandatory for lock-derived or mutating capabilities.
2. Build the minimal safe scan input for manifest-only npm without reading
   unrelated files or broadening secret-like input allowlists.
3. Run manifest-capable read-only stages where their data contract is sound.
   Explicitly skip lock-dependent stages instead of failing preflight.
4. Emit `package_updates: unavailable` with a stable `lockfile_missing` reason
   when no safe candidate/update contract exists.
5. Keep update and snapshot creation fail closed; a manifest-only scan must not
   create an update plan or modify `package.json`.
6. Make onboarding idempotent and avoid duplicate warnings across repeated
   scans.

## Definition Of Done

- [ ] A regular root `package.json` without a lockfile is detected as Node/npm.
- [ ] `vuelta scan --json` returns the documented partial exit and structured
      capability result instead of `scan_input_invalid`.
- [ ] Available read-only findings survive the unavailable package-update
      capability.
- [ ] No snapshot is created and `update` remains unavailable.
- [ ] No manifest, source or unrelated project file is changed.
- [ ] Multiple manifests or ambiguous roots still require explicit selection
      and fail safely.

## Regression Tests

- Unit fixtures cover package.json-only, package-lock, npm-shrinkwrap,
  ambiguous lockfiles and malformed manifest input.
- Adhoc integration verifies exact archived paths and no secret-like files.
- Two consecutive scans assert the same partial contract and no new filesystem
  changes.
- The pinned Express corpus case passes its explicit fail-open contract.

## Traceability

`express-npm-manifest-only` → preflight rejected valid project shape →
manifest-level detection with lock-dependent capabilities unavailable.

[Short summary](../short/27-07-26-app-scan-flexibility-03-npm-manifest-only-scan.md)
