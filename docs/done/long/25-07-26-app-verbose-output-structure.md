---
type: task
status: done
project: app
created: 2026-07-25
area:
  - cli
  - ux
related_code:
  - app/cmd/vuelta/scan.go
  - app/cmd/vuelta/scan_test.go
related_docs:
  - docs/backlog/todo/25-07-26-app-scan-progress-indicator.md
---

**Commits:**
- app `17562c3` — "fix: structure vuelta scan --verbose output into sections"

# Structure `--verbose` Scan Output

**Status:** todo, not started
**Last checked:** 2026-07-25

## Goal

Make `vuelta scan --verbose` output scannable (sectioned, no duplication) instead of a flat wall of text, so a human reading a terminal or a log can quickly find the table, the vulnerabilities, and the warnings without re-reading everything.

## Context

Real output from `vuelta scan -d <project> --verbose`:

```
--stack is required; detected options: docker, python
--stack: python
Created project config: .../.vuelta.yaml
Scanning .../rindler-tgbot...
warning: project "rindler-tgbot" is scan-only; configure verification.steps before running update or update --dry-run
warning: project onboarding changed .vuelta.yaml or .gitignore; review and commit the versioned files, then repeat the scan before updating
Scan: rindler-tgbot
MANAGER       PACKAGE         CURRENT  LATEST  STATUS
requirements  fake-useragent  1.5.1    2.2.0   read-only
...
Result: 8 package updates found (read-only); 3 vulnerabilities found.
Vulnerability: CVE-2024-47081
Vulnerability: CVE-2026-25645
Vulnerability: CVE-2026-27205
Note: requirements.txt is read-only; automatic updates are unavailable.
Details:
  status: scan_only
  stages: preflight=succeeded, vulnerability=succeeded, alerts=not_requested, candidate=succeeded, release_age=unverified, snapshot=skipped, report=succeeded
  inputs: dependency-input
  verification: scan_only: updates are disabled until verification steps are configured
  package updates: scan_only (manifest_has_no_safe_mutation_contract)
  capability git_update_snapshot: available
Warning: project onboarding changed .vuelta.yaml or .gitignore; review and commit those versioned files, then repeat the scan before updating
Warning: updates and update --dry-run are disabled until a ready verification profile is configured
Warning: python/requirements candidates are scan-only; the manifest does not prove dependency ownership and no update snapshot will be created
Warning: release age could not be verified for one or more scan-only candidates; they cannot be updated
Warning: configured Docker egress names were already in use; Vuelta left those resources unchanged and used an isolated managed egress for this command
```

Problems observed:
- The onboarding warning about `.vuelta.yaml`/`.gitignore` is printed twice, once lowercase near the top (during onboarding) and once capitalized at the bottom (during the warnings summary) — same fact, two formats, no dedup.
- Warnings are split across two places (inline during scan, then a final summary block) instead of one place.
- Vulnerabilities print as repeated `Vulnerability: CVE-...` lines instead of a table (matching the package table style already used for `MANAGER/PACKAGE/CURRENT/LATEST/STATUS`).
- `Details:` is a flat `key: value` dump including a comma-separated `stages` string, not grouped/aligned.
- No visual separation (headers/blank lines) between onboarding output, the package table, vulnerabilities, details, and the warnings summary.

## Implementation Steps

1. Inventory every place `--verbose` writes output during a `scan` run (onboarding, table render, vulnerability list, details block, warnings summary) to find the exact sources of duplication.
2. Deduplicate warnings so each distinct condition is emitted once, in one place (prefer the final summary over inline, or vice versa — pick one).
3. Render vulnerabilities as a table consistent with the existing package table (e.g. `CVE / PACKAGE / SEVERITY` columns if severity is available).
4. Add section headers or blank-line separation between: onboarding notices, package table, vulnerabilities, details, warnings.
5. Reformat `Details:` as aligned key/value or a small table instead of a comma-joined `stages` string.
6. Keep `--no-color`/non-tty output diff-friendly (no box-drawing chars that break in dumb terminals or CI logs) unless `--no-color` already handles that.

## Definition Of Done

- [x] No warning is printed twice for the same condition.
- [x] Vulnerabilities render as a table, not repeated single lines.
- [x] Verbose output has clear section separation (onboarding / table / vulnerabilities / details / warnings).
- [x] `--no-color` output stays clean and script/log friendly.
- [x] Covered by a test or manually verified via `docker compose run --rm test`.

## Related

- Related tasks: `docs/backlog/todo/25-07-26-app-scan-progress-indicator.md`

---
[Short summary](../short/25-07-26-app-verbose-output-structure.md)
