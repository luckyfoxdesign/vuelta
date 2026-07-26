# Docker-Only Candidate Scan

**Commits:**
- app `932545f` — "fix: support docker-only candidate scans"

## What Changed

Docker-only workspaces now skip package-manager capability validation and reach the Docker candidate scanner. Runtime image digest candidates are reported through a successful `candidate` stage with `docker-registry: used`, while unsupported package-manager combinations remain rejected.

Regression coverage includes Docker workspaces with and without image configuration, unknown ecosystem pairs, the unsupported Bun capability, and the CLI scan-stage result.

[Full plan](../long/26-07-26-app-docker-only-scan-candidate-stage-fails.md)
