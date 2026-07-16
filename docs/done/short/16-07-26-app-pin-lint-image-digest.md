---
type: done_short
status: done
project: app
created: 2026-07-16
area:
  - security
related_code:
  - app/compose.yml
  - app/internal/repopolicy/compose_images_test.go
  - app/README.md
  - app/PROJECT_MAP.md
---

# Pin Lint Image Digest

**Commits:**
- app `bd375cc` — "fix: pin lint image digest"

## What Changed

- Pinned `golangci/golangci-lint:v2.12.2-alpine` to the verified official multi-platform OCI index digest.
- Added one parser-based repository policy covering every non-local-build Compose service and requiring a reviewable tag plus an exact 64-character lowercase SHA-256 digest.
- Added regressions for mutable tags, placeholder or malformed digests, missing external images, and accepted exact digest references.
- Documented platform/provenance verification and the controlled digest refresh procedure.

Verified with Compose validation, focused policy tests, `docker compose run --rm test`, `docker compose run --rm race`, `docker compose run --rm lint`, and `git diff --check`.

[Full plan](../long/16-07-26-app-pin-lint-image-digest.md)
