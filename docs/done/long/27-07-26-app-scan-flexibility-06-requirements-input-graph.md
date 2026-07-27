**Commits:**
- app `bca4ca4` — "feat: add safe requirements input graph"

---
type: task
status: todo
project: app
created: 2026-07-27
area:
  - scanning
  - python
  - diagnostics
related_code:
  - app/scanner-images/pip_tools_scan.py
  - app/scanner-images/test_pip_tools_scan.py
  - app/internal/ecosystems/adapters.go
  - app/internal/ecosystems
  - app/internal/scaninput
  - app/internal/updater
  - app/internal/updatesnapshot
  - app/cmd/vuelta/scan_test.go
  - app/acceptance/corpus.example.yaml
related_docs:
  - docs/product/architecture/ecosystem-adapters.md
source:
  kind: observation
---

# 6. Model A Safe Requirements Input Graph

**Order:** 6 of 7.

**Depends on:** `27-07-26-app-scan-flexibility-01-corpus-result-contracts` for
non-fatal structured diagnostics.

## Goal

Expand read-only Python requirements scanning from a single flat file to a
bounded, safe input graph with nested includes and constraints, while reporting
unsupported dependency forms per entry instead of failing the whole scan.

## Context

The real-world requirements cases produced useful candidates but also common
directives:

- nested `-r` requirement files;
- `-c` constraint files;
- editable installs;
- direct URL dependencies;
- non-exact pins.

These projects are valid. Some entries may be unsuitable for automated updates,
but the remaining dependencies and vulnerability results should still be
usable.

## Implementation Steps

1. Parse relative `-r` and `-c` directives into a bounded directed graph rooted
   at the explicitly selected requirements file.
2. Resolve paths lexically and canonically inside the selected project root;
   reject absolute paths, traversal, symlink escape, cycles, excessive depth,
   excessive file count and oversized aggregate input.
3. Preserve source file and line provenance for candidates, constraints and
   diagnostics without storing project file contents in reports.
4. Define entry dispositions: scanned, constrained, unsupported and invalid.
   Editable, URL/VCS and non-exact forms must produce stable typed diagnostics
   and must not contaminate supported candidates.
5. Deduplicate repeated includes deterministically and define conflict behavior
   when the same package has incompatible pins or constraints.
6. Keep the requirements ecosystem scan-only until a separate safe mutation
   contract exists; this task must not enable updates.
7. Ensure candidate and vulnerability stages can succeed independently when
   one entry or stage is unavailable.

## Definition Of Done

- [x] Nested relative requirements and constraint files are scanned within
      explicit depth/file/byte limits.
- [x] Cycles and duplicate includes terminate deterministically.
- [x] Absolute, escaping and symlinked paths are denied before file contents
      are archived.
- [x] Supported exact pins still yield candidates when neighboring entries are
      editable, URL-based or non-exact.
- [x] Diagnostics carry stable code, severity, file and line.
- [x] Requirements results remain `scan_only` and cannot create update
      snapshots.
- [x] Graphite, pydocstringformatter and nested anp-examples layouts have
      regression fixtures.

## Regression Tests

- Parser fixtures cover nested `-r`, `-c`, comments, continuations, hashes,
  cycles, duplicate includes, conflicts, URLs and editable forms.
- Security tests cover `../`, absolute paths, symlink escape, special files and
  every graph resource limit.
- Mixed-input tests assert that supported candidates survive non-fatal
  diagnostics.
- Repeated scans produce deterministic candidate and diagnostic ordering.

## Traceability

`graphite`, `pydocstringformatter`, `anp-examples` corpus observations →
bounded requirements graph → broader read-only coverage without unsafe
mutation.

[Short summary](../short/27-07-26-app-scan-flexibility-06-requirements-input-graph.md)
