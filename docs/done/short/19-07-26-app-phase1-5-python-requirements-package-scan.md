---
type: done_short
status: done
project: app
created: 2026-07-19
---

# Scan `requirements.txt` package candidates safely

**Commits:**
- app `35b0808` — "feat: add requirements package scans"

## What Changed

- Added automatic `python/requirements` detection for projects whose only supported Python dependency manifest is a root `requirements.txt`.
- Generalized the self-contained PyPI metadata helper to scan reviewed exact pins without invoking pip, installing dependencies, following includes, or executing project code.
- Added bounded structured diagnostics for unsupported records while preserving candidates from other valid lines.
- Requirements candidates are explicitly scan-only: JSON reports `manifest_has_no_safe_mutation_contract`, and no snapshot or update command is created.
- Added config-init, CLI, scanner, snapshot-rejection, documentation, and real-engine matrix coverage; Docker tests, race checks, lint, acceptance compilation, and scanner-image tests pass.

[Full plan](../long/19-07-26-app-phase1-5-python-requirements-package-scan.md)
