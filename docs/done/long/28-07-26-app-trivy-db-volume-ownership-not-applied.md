---
type: done_long
status: done
project: app
created: 2026-07-28
area:
  - cli
  - scan
  - vulnerability
related_code:
  - app/internal/scancontainer/scancontainer.go
  - app/internal/vulnscan/database.go
  - app/internal/vulnscan/vulnscan.go
related_docs:
  - docs/done/short/27-07-26-app-scan-flexibility-05-pnpm-scanner-robustness.md
source:
  kind: observation
---

**Commits:**
- app `f9bb5d5` — "fix: stabilize Trivy cache lifecycle"

# Trivy DB Cache Volume Ownership Fix Never Reaches The Volume — Vulnerability Stage Always `permission denied`

**Status:** done; full corpus verification split to the timeout/orphan bug
**Last checked:** 2026-07-28

## Goal

`vuelta scan` should complete the vulnerability stage instead of always degrading to `partial` because Trivy cannot write its database into the managed cache volume.

## Context

Found while rebuilding the CLI (`make build`) and rerunning `scripts/corpus-scan.sh` against the corpus cases that had previously failed. After the rebuild, every ecosystem/candidate-scanner stage (pnpm, pip-tools, npm-manifest-only, requirements-input-graph, bun-capability) behaved correctly — the recent fixes in those areas are confirmed working. The only stage still failing across all 14 corpus cases is `vulnerability`:

```
trivy filesystem scan: Trivy database acquisition failed: category=invalid_database, attempts=1
...
open /tmp/trivy/db/trivy.db: permission denied
```

Ruled out as "stale environment state":
- Deleted and let Docker recreate the named cache volume (`vuelta-trivy-db-<hash>`) — same failure afterward.
- Removed leftover `vuelta-scan-*` / `vuelta-managed-egress-proxy-*` containers and their networks (8h-old orphans that briefly produced a different `category=policy` egress error) — cleaning those up reverted the failure back to `invalid_database`, confirming they weren't the real cause either.

Manually inspecting the volume after a full writable acquisition attempt ran against it:

```
$ docker run --rm -v vuelta-trivy-db-<hash>:/data alpine ls -la /data
drwxr-xr-x  2 root root  4096 .
drwxr-xr-x  1 root root  4096 ..
```

Still `root:root`, empty. `internal/scancontainer/scancontainer.go:141-152` is supposed to fix this: for every writable Trivy request it `docker cp -a`'s a tar archive containing a single `tmp/trivy/db/` directory header (`Uid: 65532, Gid: 65532, Mode: 0o700`) into a **stopped, never-started** loader container that has the volume mounted at that path (`scancontainer.go:118-123`), then commits and discards the loader. The final container later runs as `65532:65532` (`scancontainer.go:308-309`) and mounts the same named volume directly (`scancontainer.go:339`), expecting it to already be owned by `65532:65532`.

That `cp`-into-a-stopped-container step is running (confirmed via `database.go`'s retry/attempt accounting — the writable acquisition path, not just the read-only probe, is what's failing), but it never changes the actual ownership on the named volume's backing data. Suspected cause: `docker cp` into a volume mount point on a container that was `create`d but never `start`ed does not reliably propagate to the volume itself under Docker Desktop for Mac (gRPC-FUSE/VirtioFS) — the copy may be landing on a throwaway layer instead of the live volume mount. Unconfirmed whether this reproduces on Linux Docker (likely why CI hasn't caught it).

## Implementation Steps

1. Reproduce locally: delete the named `vuelta-trivy-db-*` volume, run a scan against any project, confirm the vulnerability stage fails with `invalid_database` / `permission denied`, and confirm via `docker run --rm -v <volume>:/data alpine ls -la /data` that ownership is still `root:root` afterward.
2. Replace the ownership-fix mechanism with one that reliably applies to the live volume — e.g. `docker run --rm -v <volume>:/tmp/trivy/db --user 0:0 <minimal-image> chown 65532:65532 /tmp/trivy/db && chmod 0700 /tmp/trivy/db` as a short-lived *started* container, instead of `docker cp` into a stopped one. Keep the same security posture (no host mount, pinned digest, no shell access to arbitrary images).
3. Confirm the fix under both the local dev Docker setup and CI's Docker (if they differ) since this looks environment-dependent.
4. Re-run `scripts/corpus-scan.sh` against the previously-failing report and confirm the vulnerability stage now succeeds (or degrades only for legitimate reasons, e.g. real network policy).

## Definition Of Done

- [x] A fresh `vuelta-trivy-db-*` volume ends up owned `65532:65532` after the first writable Trivy acquisition attempt, verified by direct volume inspection.
- [x] `vuelta scan` against a project with reachable network completes the vulnerability stage instead of degrading to `partial` with `invalid_database`.
- [x] Regression test covers the ownership-fix mechanism directly (not just an end-to-end scan), so a future refactor can't silently break it again.
- [ ] `scripts/corpus-scan.sh` run against the corpus shows the vulnerability stage no longer failing for these 14 previously-broken cases.

The 14-case verification is blocked by
`docs/backlog/bugs/28-07-26-app-scan-timeout-leaves-docker-egress-orphans.md`:
vulnerability succeeds before the first externally timed-out case, then the
orphaned scanner and fallback egress resources cause later cases to fail with
`category=policy`. The focused fresh-volume case passes both harness passes.

## Related

- Corpus harness: `scripts/corpus-scan.sh`, `acceptance/corpus.example.yaml`.
- Timeout/orphan blocker: `docs/backlog/bugs/28-07-26-app-scan-timeout-leaves-docker-egress-orphans.md`.
- Not related to and does not block: `docs/done/short/27-07-26-app-scan-flexibility-05-pnpm-scanner-robustness.md` and the other recent `app-scan-flexibility-*` fixes — those are confirmed working correctly in this same investigation.

---
[Short summary](../short/28-07-26-app-trivy-db-volume-ownership-not-applied.md)
