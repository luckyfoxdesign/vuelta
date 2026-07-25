# Resolve Image Digests At Scan Time Instead Of Asking The User For Them

**Commits:**
- app `7b671fc` — "feat: resolve image digests at scan time instead of requiring them in config"

## What Changed

- `.vuelta.yaml` now records image intent (a tag or an explicit digest); onboarding no longer requires or writes a hand-pasted `sha256:` digest for the docker stack, so a tag-pinned `Dockerfile` with `build: .` compose services onboards and scans.
- The scanner resolves a tag to an exact digest per scan by reusing Trivy's own registry resolution (`Metadata.RepoDigests`) — no new client or host `docker` call — and classifies every image reference into a tier: exact digest, explicit compose `image:` tag, or Dockerfile `FROM` tag (base-image proxy). Tier-3 output states plainly that the base image, not the built artifact, was scanned, and downgrades further when the Dockerfile installs OS packages.
- An unresolvable reference (`FROM scratch`, unreachable registry, no reference at all) is a loud, structured tier-4 skip — visible in human output and the JSON envelope — rather than a hard failure; `--require-image-scan` turns it into exit code 7 for CI. A digest-pinned scan failure remains a hard failure, unchanged.
- Each scan records what it actually scanned (reference, resolved digest, platform, tier, timestamp) and diffs against the previous scan's `.vuelta/last-image-scan.json` to surface base-image drift explicitly.

[Full plan](../long/26-07-26-app-image-scan-digest-resolution.md)
