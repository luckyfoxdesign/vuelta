---
type: done_long
status: done
project: app
created: 2026-07-19
area:
  - scanning
  - python
  - dependencies
  - compatibility
related_code:
  - app/internal/toolchain
  - app/internal/configinit
  - app/internal/scanner
  - app/internal/scaninput
  - app/internal/updater
  - app/internal/localupdate
  - app/scanner-images/pip_tools_scan.py
related_docs:
  - docs/done/long/19-07-26-app-phase1-2-adaptive-toolchain-resolution.md
  - docs/done/long/17-07-26-app-phase1-3-self-contained-package-scanner-images.md
  - docs/done/long/19-07-26-app-phase1-4-python-requirements-vulnerability-scan.md
source:
  kind: observation
---

**Commits:**
- app `35b0808` — "feat: add requirements package scans"

# Add safe package candidate scans for `requirements.txt`-only Python projects

**Status:** done on 2026-07-20; package-update semantics intentionally remain out of scope.
**Order:** фаза 1, шаг 5 — после resolver/image-фундамента шагов 2–3 и
vulnerability-input fix шага 4; поставляет Python-профиль для шага 6.

## Goal

Vuelta reports outdated exact dependencies from a common Python project whose
only dependency manifest is `requirements.txt`, without pretending it is a
pip-tools `requirements.in`/`requirements.txt` pair and without enabling an
unsafe update path.

## Context

Current Python support recognizes Poetry, uv, and pip-tools. The pip-tools
scanner deliberately reads direct exact pins from `requirements.in`; its
update path rewrites that source file and recompiles `requirements.txt`.

A hand-maintained `requirements.txt` has no separate source/lock boundary and
does not reveal whether a pin is direct, transitive, or generated. Reusing the
pip-tools update contract would therefore allow Vuelta to rewrite dependencies
whose ownership it cannot prove. Candidate discovery is still safe and useful
because it is read-only.

## Design

- Introduce an explicit detected manifest kind, `python/requirements`,
  distinct from `python/pip-tools`.
- Candidate discovery parses the reviewed root `requirements.txt` directly
  and queries bounded PyPI metadata through the hardened egress path. It does
  not install the requirements or execute pip/project code.
- Reuse and generalize `vuelta-pip-tools-scan`; do not call
  `pip list --outdated`, since that reports scanner-image packages rather than
  project dependencies.
- Accept normalized exact direct records such as `name==version` and
  `name[extra]==version`, with bounded markers/comments. Emit per-line
  diagnostics for ranges, URLs, editable installs, hashes, nested `-r`/`-c`
  includes, malformed records, or ambiguous duplicates. Do not follow
  additional files.
- Classify the project as scan-only for package updates: return candidates but
  create no update snapshot and print no `Next: vuelta update ...` command.
- JSON reports `package_updates.status: scan_only` and the stable reason
  `manifest_has_no_safe_mutation_contract`.
- A future update feature must require a separate reviewed contract, such as
  explicit ownership metadata or migration to pip-tools/uv.

## Implementation Steps

1. Extend declarative detection and adaptive toolchain resolution with the
   `requirements.txt`-only manifest kind.
2. Generalize the metadata scanner to accept a selected reviewed requirements
   file while preserving exact-pin parsing, response limits, canonical package
   names, and release-age handling.
3. Add a self-contained scanner profile/image path for the new kind, reusing
   the phase 1 scanner-image Docker layer cache.
4. Return candidates as a scan-only result and explicitly suppress snapshot
   creation/update routing.
5. Update CLI help, config-init diagnostics, runbook, fixtures, and JSON
   contract documentation.

## Definition Of Done

- [x] A root `requirements.txt`-only project is detected without manual
  package-manager configuration.
- [x] Exact pinned dependencies produce correct current/target candidates from
  project input, not scanner-image packages.
- [x] Scan installs nothing and never executes pip, setup hooks, project code,
  nested includes, or project package-manager configuration.
- [x] Candidate output is explicitly scan-only; no snapshot or update command
  is produced.
- [x] Unsupported requirement records are bounded, actionable diagnostics and
  do not hide candidates from other valid records.
- [x] Vulnerability and package stages remain independent and can return a
  partial result when only one stage succeeds.

## Regression Tests

- Exact pins, extras, markers, comments, normalized names, and duplicate pins.
- Ranges, direct URLs, editable installs, hashes, `-r`, `-c`, and malformed or
  oversized records.
- Mock PyPI timeout, non-JSON/oversized response, missing release, and release-
  age unavailable.
- Scanner image contains unrelated installed packages: none appear as project
  candidates.
- Candidate result cannot be consumed by `update`, even if a caller forges a
  snapshot ID from another manager.
- Real-engine matrix fixture: `requirements.txt` only, an outdated exact
  dependency, clean-worktree assertion, and no project-code execution path.

## Verification

- `docker compose run --rm test`
- `docker compose run --rm race`
- `docker compose run --rm lint`
- Real-engine acceptance package compiled with the `realengine` build tag.
- Production `python-pip-tools.Dockerfile` built with scanner version `1.1.0`;
  all seven embedded Python tests passed.

The networked real-engine matrix was not executed because it requires an
external reviewed matrix and a released scanner-image digest.

[Short summary](../short/19-07-26-app-phase1-5-python-requirements-package-scan.md)
