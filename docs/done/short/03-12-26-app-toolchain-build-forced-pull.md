---
type: done_short
status: done
project: app
created: 2026-12-03
---

# Repair toolchain build cannot run behind a TLS-intercepting proxy with rate-limited Docker Hub

**Commits:**
- app `32f5440` — "fix: build scanner and egress images without forced registry pulls"

## What Changed

- Scanner and egress proxy builds no longer pass `--pull`; a base present locally
  is reused, Docker pulls only when it is absent. Scanner Dockerfiles dropped the
  `# syntax=docker/dockerfile:1.7` frontend pin.
- `update.egress.ca_certificate_file` is admitted with the run-container rules and
  passed to `node-ncu`/`node-pnpm` builds as BuildKit secret `vuelta_machine_ca`,
  mounted only for `npm install`; not in layers, build cache or cache key.
- Real-engine evidence: local-only base builds without registry contact (old
  `--pull` fails); through mitmproxy npm fails without CA and installs npm/ncu and
  pnpm with it; final image carries no CA. Gates test/lint/race/build green.
- Branch is based on unmerged `fix/machine-ca-trust` (99e2c7b) and must land with or
  after it. Found separately: isolated `DOCKER_CONFIG` hides macOS user buildx, so
  toolchain builds fall back to the legacy builder there (not fixed).

---
[Full plan](../long/03-12-26-app-toolchain-build-forced-pull.md)
