# Minimal allowlisted scanner input contexts

**Commits:**
- app `4c20337` — "fix: isolate scanner input contexts"

## What Changed

- Replaced live-repository scanner mounts with exact per-stage tracked allowlists for package candidates, dependency CVEs, Docker manifests, and vulnerability policy identity.
- Added ownership, containment, tracked/ignored, regular-file, secret-like name, credential-bearing config, size/count/depth, and cancellation checks before Docker starts.
- Added a stopped-loader lifecycle that transfers an in-memory archive without a host staging tree, then runs a separate read-only non-root scanner from an ephemeral immutable image ID and cleans every resource.
- Kept package-manager configuration opt-in only and added path-free input-category diagnostics.
- Introduced format-3 snapshots that bind the canonical stage set, exact input manifest, and content hashes, with update-time revalidation before mutation.
- Added regression coverage for `.env`, credential files, unrelated source, symlinks, hardlinks, sockets, limits, cleanup, cancellation, and snapshot invalidation.
- Verified full Docker tests, race detection, golangci-lint, diff checks, and absence of leftover scan containers/images.

[Full plan](../long/17-07-26-app-minimal-scan-input-contexts.md)
