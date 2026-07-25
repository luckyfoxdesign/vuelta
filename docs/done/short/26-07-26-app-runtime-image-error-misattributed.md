# Missing Runtime Image Digest Is Reported As Ambiguous Detection

**Commits:**
- app `7491e74` — "fix: stop mislabeling scan config-validation failures as ambiguous detection"

## What Changed

- `ambiguousStackError` (`cmd/vuelta/scan_config.go`) now only applies "ambiguous detection" wording to an actual `*configinit.MissingValueError`; any other error (e.g. a `cfg.Validate()` failure such as a missing digest-pinned runtime image) surfaces unwrapped, under its own message.
- Added `TestSelectScanConfigurationMissingRuntimeDigestSurfacesValidationNotAmbiguity`, reproducing the bug's exact repro and asserting the error names `docker_images.runtime_images` without the word "ambiguous".
- Scoped to Defect 1 only, per the task's Sequencing note: Defects 2 (offering a dead-end `docker` stack option) and 3 (no `--runtime-image` flag on `scan`) are deliberately left for `docs/backlog/todo/26-07-26-app-image-scan-digest-resolution.md`, which resolves digests at scan time and would otherwise force this narrower fix to be reversed.

---
[Full plan](../long/26-07-26-app-runtime-image-error-misattributed.md)
