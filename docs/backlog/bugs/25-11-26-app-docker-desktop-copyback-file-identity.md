---
type: bug
status: todo
project: app
created: 2026-11-25
area:
  - acceptance
  - compatibility
  - containers
related_code:
  - app/acceptance/npm_transitive_fix_test.go
  - app/acceptance/vulnerability_fix_test.go
  - app/internal/scaninput/archive.go
  - app/internal/adhoc/adhoc.go
source:
  kind: observation
---

# Investigate file identity rejection after copyback in Docker Desktop acceptance

Observed during SM-04.13 on macOS/arm64 with a Linux test runner using a
host-shared temporary directory on Docker Desktop. Transitive npm repaired its
lockfile and Alpine candidates accepted 3.19.2, but final tracked rescans returned
`allowlisted scan input ... changed during validation`. Both results correctly
remained partial; no clean-result claim was made.

The rejection comes from the existing `os.SameFile` comparison between Lstat
and the opened file's Fstat in scaninput. Production scaninput, remediation and
adhoc were unchanged by phase 3. A shared-filesystem inode/cache effect after
atomic replacement is a hypothesis, not a confirmed root cause.

Reproduce the same cases on one selected engine and compare native host CLI,
Docker Desktop runner and native Linux filesystem behavior. Capture only
non-secret file identity metadata for synthetic allowlisted fixtures. Preserve
symlink, hardlink, ownership and file-replacement defenses; do not skip SameFile
or declare an incomplete scan successful. The updated real-engine script pins
both its runner and child containers to the requested Docker endpoint and gives
each test an isolated egress namespace.

Evidence: `/tmp/vuelta-phase3-realengine.log` (initial Docker Desktop run),
SM-04.13 acceptance notes. Native CLI npm/transitive/Poetry/malicious repair passed
on the previously attested OrbStack endpoint; final phase-3 results are recorded
in the active task. Network acquisition/egress overlap failures are separate
from this file-identity observation.

Final SM-04.13 evidence: the same real-engine cases passed on an explicitly
selected OrbStack runner/daemon with isolated egress networks (200.533s), and
native CLI acceptance passed including selected-image independent rescan.
Docker Desktop itself was not reaccepted after this observation; keep this
compatibility investigation open.
