**Commits:**
- app `86ef3da` — "fix: scan pip-tools projects without pyproject"

---
type: task
status: todo
project: app
created: 2026-07-27
area:
  - scanning
  - python
  - ecosystems
related_code:
  - app/internal/ecosystems/adapters.go
  - app/internal/ecosystems
  - app/internal/toolchain/toolchain.go
  - app/internal/toolchain/toolchain_test.go
  - app/internal/scaninput
  - app/acceptance/corpus.example.yaml
source:
  kind: observation
---

# 4. Scan Pip-Tools Projects Without Pyproject Metadata

**Order:** 4 of 7.

**Depends on:** runtime selection policy from
`27-07-26-app-scan-flexibility-02-runtime-constraint-compatibility`.

## Goal

Support valid pip-tools projects whose dependency contract consists of
`requirements.in` and compiled requirements files without a
`pyproject.toml`.

## Context

Three pinned pip-tools projects reached candidate discovery and then became
partial because the adapter unconditionally attempted to read
`pyproject.toml`. Pip-tools does not require that file. Its absence means the
project has no explicit Python runtime constraint, not that the project is
invalid.

## Implementation Steps

1. Make Python project metadata optional for the pip-tools adapter and keep the
   input contract centered on the detected requirements source/compiled pair.
2. When no runtime constraint is declared, choose the documented default
   embedded Python profile deterministically and mark its source as `default`.
3. Parse runtime metadata when an allowlisted `pyproject.toml` is present, but
   do not synthesize or require it.
4. Keep requirements include/constraint/hash handling inside the approved
   scanner input graph and do not walk arbitrary project files.
5. Distinguish missing optional metadata from unreadable or malformed metadata
   that was explicitly selected.
6. Preserve scan-only/fail-open output if some dependency directives remain
   unsupported; do not discard vulnerability or candidate results.

## Definition Of Done

- [x] A pip-tools source/compiled pair scans without `pyproject.toml`.
- [x] The structured toolchain result explains that the default Python runtime
      was selected due to absent project metadata.
- [x] Present valid runtime metadata constrains toolchain selection.
- [x] Present malformed selected metadata yields an actionable typed result.
- [x] Hashes and constraints do not cause unrelated files to be archived.
- [x] The three pinned pip-tools corpus cases no longer fail solely because
      `pyproject.toml` is absent.

## Regression Tests

- Adapter fixtures cover no pyproject, valid project metadata, malformed
  metadata, hashes, `-c` constraints and nested relative sources.
- Scan-input tests assert the exact allowlisted file set and traversal denial.
- Toolchain tests assert deterministic default selection and compatible
  metadata-constrained selection.
- Corpus-focused tests reproduce gcpdiag, AWS CDK structure and Dallinger
  dependency layouts without network access.

## Traceability

`gcpdiag`, `aws-cdk-project-structure-python`, `Dallinger` corpus failures →
optional Python metadata → valid pip-tools scan with deterministic default
runtime.

## Completion Verification

- `docker compose run --rm test`
- `docker compose run --rm race`
- `docker compose run --rm lint`

[Short summary](../short/27-07-26-app-scan-flexibility-04-pip-tools-without-pyproject.md)
