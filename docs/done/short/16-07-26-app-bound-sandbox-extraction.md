# Bound sandbox archive extraction

**Commits:**
- app `059965e` — "fix: bound sandbox archive extraction and fix partial-sandbox cleanup"

## What Changed

- Added compiled-in `archiveLimits` internal policy for sandbox extraction: 512 MiB per file, 2 GiB total, 200k entries, path depth 32, path name 512 bytes; limits are never read from the repository or user config.
- `extract` now counts every tar member (including PAX metadata) against the entry budget, rejects negative or over-limit declared sizes before writing, tracks the total-bytes budget, and verifies the actual copied byte count matches the declared header size behind an `io.LimitReader`.
- `safeArchivePath` checks name length before anything else so errors never echo an unbounded path, then enforces the depth limit; existing traversal, `.git`, symlink, and special-file protections are unchanged.
- `git archive` is killed when extraction fails, so `Wait` cannot block on a pipe nobody reads.
- Fixed a pre-existing cleanup bug found by the new tests: the deferred partial-sandbox removal read the named return `dir`, which error paths had already reset to `""`, so partial sandboxes were silently left behind on any extraction failure.
- Added regression tests: synthetic in-memory tars exceeding each limit separately, declared/actual size mismatch, an end-to-end over-deep repo verifying fail-closed behavior with no leftover `vuelta-sandbox-*` directories, and a cleanup-removes-sandbox check. Docker `test`, `race`, and `lint` all pass.

[Full plan](../long/16-07-26-app-bound-sandbox-extraction.md)
