# Ambiguity Error Names A `--stack` Flag That `scan` Rejects

**Commits:**
- app `a8a1ceb` — "feat: extract ecosystem adapters and add deterministic stack resolution" (prior commit; already fixed this bug, no new app commit needed)

## What Changed

No new code was needed: the companion task `25-07-26-app-stack-resolution-ux` already fixed this bug when it added `--stack` to `scan` and rewrote the ambiguity error to name the actual working non-interactive command. This task verified that fix against the bug's exact repro and Definition of Done — unit tests (`TestSelectScanConfigurationStackFlagResolvesAmbiguity`, `TestSelectScanConfigurationAmbiguousStackNamesWorkingFix`), `vuelta help scan` listing `--stack`, and a live run against a throwaway Docker+Python fixture confirming `--stack python --no-input --verbose --json` is accepted and resolves onboarding — then closed it as verified-fixed rather than reopening overlapping work.

---
[Full plan](../long/25-07-26-app-stack-flag-missing.md)
