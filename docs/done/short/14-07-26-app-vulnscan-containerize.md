# Containerized vulnerability scanner

**Commits:**
- app `8ec3667` — "feat: containerize vulnerability scanner"

## What Changed

Vulnerability scans now run from digest-pinned, hardened Docker containers through the fail-closed egress proxy. Trivy scans include development dependencies and report current findings without relying on host scanner binaries.

[Full plan](../long/14-07-26-app-vulnscan-containerize.md)
