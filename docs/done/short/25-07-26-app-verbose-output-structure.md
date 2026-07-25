---
type: done_short
status: done
project: app
created: 2026-07-25
area:
  - cli
  - ux
related_code:
  - app/cmd/vuelta/scan.go
  - app/cmd/vuelta/scan_test.go
---

# Structure `--verbose` Scan Output

**Commits:**
- app `17562c3` — "fix: structure vuelta scan --verbose output into sections"

## What Changed

- Unified the two slightly different onboarding-warning strings into one `onboardingChangedWarning` constant; `writeHumanScanResults` now takes the command-level warnings already printed and skips any per-project `Warning:` that duplicates one of them.
- Threaded `vulnscan.Finding` (package/severity, previously discarded before reaching the CLI) into a new `scanResult.VulnerabilityFindings` field (`json:"-"`, so the `--json` contract is unchanged) and render vulnerabilities as a `CVE / PACKAGE / SEVERITY` table instead of repeated `Vulnerability: ...` lines.
- Extracted a generic `writeTable` helper shared by the package and vulnerability tables.
- Added `Packages:` / `Vulnerabilities:` / `Details:` / `Warnings:` section headers with blank-line separation; reformatted `Details:` as aligned key/value with one line per stage instead of a comma-joined `stages` string.
- No ANSI/color was used in this output path before or after, so `--no-color`/non-tty output stays plain text.

Verified with `docker compose run --rm test` and `docker compose run --rm lint` (both clean).

---
[Full plan](../long/25-07-26-app-verbose-output-structure.md)
