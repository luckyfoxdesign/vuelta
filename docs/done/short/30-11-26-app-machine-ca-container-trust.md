---
type: done_short
status: done
project: app
created: 2026-11-30
---

# Preserve TLS verification behind an explicitly trusted machine proxy CA

**Commits:**
- app `99e2c7b` — "fix: propagate explicit machine CA trust into isolated containers"
- app `3a36bf0` — "Merge pull request #1 from luckyfoxdesign/fix/machine-ca-trust"

## What Changed

- Opt-in machine `update.egress.ca_certificate_file` admits one bounded public-CA-only
  PEM bundle (absolute clean `.crt`, no symlinks, no group/world write, no private
  blocks); project config cannot supply trust authority.
- New `internal/containertrust`: scanner gets the CA as a separate read-only layer
  outside `/project`; repair/discovery containers get a temporary read-only copy,
  removed after the run. TLS verification, system roots, image pins, non-root and
  egress allowlist are unchanged.
- Gates green locally and in native CI; Linux binary identity and checksum verified.
- Cloud acceptance (worker PR #8 pins the `99e2c7b` binary): Trivy DB downloaded,
  `scan_exit=5`. Source PR #1 merged as `3a36bf0`.
- Follow-up bug: `docs/backlog/bugs/06-12-26-app-trivy-db-bad-gateway-unclassified.md`.

[Full plan](../long/30-11-26-app-machine-ca-container-trust.md)
