# Verify profile 03 — pin the script body against silent drift

**Commits:**
- app `3832693` — "feat: pin verification script bodies"

## What Changed

- Added an optional, algorithm-versioned `script_body_hash` to package-backed
  verification steps and records it during onboarding or explicit approval.
- Rejects safe-to-safe package script drift during configuration validation,
  scan snapshot readiness, update preflight, and immediately before Docker
  execution without exposing the script body.
- Keeps legacy profiles warning-only, leaves non-package commands unchanged,
  and lets `project verify approve` refresh a ready profile after review.
- Defines whitespace behavior: JSON formatting is ignored, while every byte in
  the decoded script string is significant.
- Added regression coverage for unchanged scripts, drift, legacy execution,
  re-approval, missing scripts, non-package commands, and pre-Docker blocking.

[Full plan](../long/01-08-26-app-verify-profile-03-pin-script-body.md)
