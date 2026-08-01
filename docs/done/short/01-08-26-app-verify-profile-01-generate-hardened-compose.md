# Verify profile 01 — generate the hardened verification Compose service

**Commits:**
- app `8a27d61` — "feat: generate hardened verification compose"

## What Changed

- Added `vuelta project verify init` with directory and script selection options,
  fail-closed digest resolution, and no-overwrite atomic output for
  `compose.verify.yml`.
- Generated Compose services now use adapter-owned package-manager environment,
  detected runtime and platform metadata, non-root execution, a read-only root,
  fixed centralized resource limits, and an internal-only network.
- Re-validated generated documents through the production Compose allowlist
  before writing, and made `read_only: true` mandatory for all verification
  services.
- Added coverage for real-project runtime cases, ambiguity and unsafe scripts,
  unsupported stacks, digest failures, overwrite protection, package-manager
  rendering, CLI wiring, and validator round trips.

[Full plan](../long/01-08-26-app-verify-profile-01-generate-hardened-compose.md)
