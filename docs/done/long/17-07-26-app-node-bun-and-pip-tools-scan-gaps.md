---
type: task
status: done
project: app
created: 2026-07-17
area:
  - scanning
  - compatibility
  - containers
related_code:
  - app/internal/updater/snapshot.go
  - app/scanner-images/bun-ncu.Dockerfile
  - app/scanner-images/python-pip-tools.Dockerfile
related_docs:
  - docs/done/long/17-07-26-app-real-engine-scan-acceptance-matrix.md
  - docs/backlog/todo/17-07-26-app-toolchain-capability-profiles.md
  - docs/backlog/todo/17-07-26-app-self-contained-package-scanner-images.md
source:
  kind: observation
---

**Commits:**
- app `063613a` — "fix: close pip-tools and bun scan gaps"

# Fix node/bun and python/pip-tools scan gaps

**Status:** done
**Last checked:** 2026-07-18

## Goal

`node/bun` and `python/pip-tools` are the only two toolchain profiles in the
real-engine acceptance matrix that do not produce a correct scan today. Both
gaps were found and reproduced against real tools on Docker Desktop macOS
arm64 (not mocked/fake-docker tests) while filling out
`17-07-26-app-real-engine-scan-acceptance-matrix.md`. Neither is a one-line
flag fix; each needs its own scanning strategy decision.

## Context

### node/bun: ncu is incompatible with the mandatory egress proxy under Bun

`scanner-images/bun-ncu.Dockerfile` installs `npm-check-updates` via
`bun add --global`, then runs the resulting `ncu` binary under Bun's runtime.
Reproduced directly (bypassing Vuelta) with the exact hardened flags
(`--read-only`, egress-proxy `HTTP_PROXY`/`HTTPS_PROXY`, non-root user):

```
ncu --verbose
...
 lodash  FetchError: request to https://registry.npmjs.org/lodash failed,
 reason: fetch() proxy.url must be a non-empty string
```

This reproduces even with `npm_config_proxy`/`npm_config_https_proxy` set
explicitly (npm's own config shows the proxy correctly). The failure is inside
ncu's bundled `npm-registry-fetch`/proxy-agent stack, which does not fully
work under Bun's fetch/HTTP implementation once a proxy is involved — this is
a Bun/Node-compat gap, not a Vuelta configuration problem.

Bun's own native `bun outdated` command exists and would sidestep ncu
entirely, but has no documented stable machine-readable output mode (no
`--format json` equivalent as of Bun 1.3.14), so it cannot be parsed safely
today.

### python/pip-tools: candidate scan reports on the scanner image, not the project

`pip list --outdated` lists packages **installed in the running environment**.
Vuelta's read-only scan never runs `pip install -r requirements.txt` (by
design — no arbitrary project code/dependencies execute during scan), so the
only package pip-tools' `pip list --outdated` can ever see is `pip` itself, as
shipped in the scanner image:

```
pip list --outdated --format=json --disable-pip-version-check
[{"name": "pip", "version": "25.0.1", "latest_version": "26.1.2", ...}]
```

The project's actual pinned dependencies in `requirements.in`/`requirements.txt`
are never inspected. A pip-tools scan can therefore produce a "ready" snapshot
whose only candidate is the scanner's own pip version — unrelated to, and
potentially masking, real outdated dependencies in the project.

Separately (already fixed in this pass, unrelated to the above): the
`plannedArgs` update command for pip-tools (`pip-compile --upgrade-package
X==Y requirements.in`) also fails closed against an exact pin in
`requirements.in`, the same way poetry/uv did — that class of bug is fixed by
rewriting the pin before compiling, but is moot until scanning itself is
fixed.

## Implementation Steps

1. node/bun: decide the scanning strategy — either (a) find/pin an ncu release
   or proxy-agent configuration confirmed to work under Bun, (b) run ncu under
   a real Node.js binary bundled alongside Bun in the same image (defeats the
   "one runtime per image" design goal, needs explicit sign-off), or (c) wait
   for/track upstream Bun fetch-proxy compatibility and mark `node/bun`
   unsupported with an actionable diagnostic in the meantime.
2. python/pip-tools: change the scanner to read `requirements.in`/`.txt`
   pins directly (already available via the allowlisted manifest contract)
   and query PyPI JSON metadata for each pinned package's latest release,
   instead of `pip list --outdated`. Keep it read-only: no `pip install`.
3. Once python/pip-tools scanning is fixed, verify the already-fixed update
   path (rewrite the pin in `requirements.in`, then plain `pip-compile
   requirements.in`, no `--upgrade-package`) end to end.
4. Add both profiles back to the real-engine acceptance matrix once fixed;
   until then keep them out of the passing local matrix rather than skipping
   silently.
5. If node/bun stays unsupported for a release, make `config init` and the
   toolchain resolver's diagnostic explicit about why, rather than a generic
   `docker command failed`/`toolchain_incompatible`.

## Definition Of Done

- [x] `node/bun` candidate scan works against the real, proxied egress path,
  or is explicitly documented as unsupported with an actionable reason.
- [x] `python/pip-tools` candidate scan reflects the project's actual pinned
  dependencies, not the scanner image's own installed packages.
- [x] `python/pip-tools` passes the real-engine acceptance matrix (scan +
  update --dry-run) on Docker Desktop macOS arm64. `node/bun` is intentionally
  excluded under the unsupported alternative above.
- [x] `docs/runbook-local.md` toolchain-profile catalog notes any remaining
  per-manager limitation.

## Outcome (2026-07-18)

- Added the versioned `vuelta-pip-tools-scan` helper. It accepts only direct
  exact `requirements.in` pins, queries bounded PyPI JSON metadata through the
  mandatory proxy, rejects external/recursive/unpinned inputs, and never
  installs project dependencies.
- Pip-tools updates now rewrite every reviewed exact pin and run one plain
  `pip-compile requirements.in`; scanner recheck still happens before the
  first sandbox mutation.
- `node/bun` now fails before Docker and during project onboarding with an
  actionable explanation. The Bun image remains only as an upstream
  compatibility fixture; no Node runtime was added to it.
- Security post-check now scans the already synchronized and allowlist-checked
  landing copy—the exact commit candidate—rather than container-owned sandbox
  inodes.
- Fixed Docker Desktop identity detection for daemon names reported as
  `docker-desktop`.

## Verification (2026-07-18)

- `docker compose run --rm test` — passed.
- `docker compose run --rm lint` — passed, 0 issues.
- `docker compose run --rm race` — passed.
- `python-pip-tools.Dockerfile` build — passed; four embedded hermetic scanner
  tests passed.
- Hardened live scan (`read-only`, `noexec`, non-root, mandatory proxy) found
  `requests` from the project fixture, not scanner-image packages.
- Digest-pinned real-engine matrix on Docker Desktop macOS arm64 passed the
  complete `config validate → scan → snapshot → update --dry-run` flow.

## Related

- Acceptance matrix: `17-07-26-app-real-engine-scan-acceptance-matrix.md`
- Toolchain profiles: `17-07-26-app-toolchain-capability-profiles.md`
- Scanner images: `17-07-26-app-self-contained-package-scanner-images.md`

[Short summary](../short/17-07-26-app-node-bun-and-pip-tools-scan-gaps.md)
