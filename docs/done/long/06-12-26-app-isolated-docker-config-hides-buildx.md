---
type: done_long
status: done
project: app
created: 2026-12-06
area:
  - toolchain
  - containers
  - docker
related_code:
  - app/internal/dockerexec/dockerexec.go
  - app/internal/toolchain/build.go
  - app/internal/egress/egress.go
  - app/internal/dockerexec/plugins.go
  - app/cmd/vuelta/scan.go
source:
  kind: observation
---

**Commits:**
- app `c579081` — "fix: expose a verified buildx plugin to the isolated Docker config"

# Isolated Docker config hides user-installed buildx, so embedded image builds fall back to the legacy builder

**Status:** done — app branch `fix/toolchain-build-offline-base`; gates and OrbStack end-to-end smoke pass
**Last checked:** 2026-12-06

## Goal

On hosts where buildx is a per-user CLI plugin (macOS with OrbStack or Docker
Desktop), embedded scanner and egress proxy builds run through BuildKit, the same
as on Linux. Today they fall back to the legacy builder and fail.

## Context

- Found while working on `03-12-26-app-toolchain-build-forced-pull` (app `32f5440`).
- `internal/dockerexec/dockerexec.go` runs every Docker CLI command with
  `DOCKER_CONFIG` and `HOME` pointing at a fresh `0700` directory whose `config.json`
  is `{}` (`prepareConfigDir`). This keeps credentials and ambient config out, but the
  CLI then looks for plugins only in `$DOCKER_CONFIG/cli-plugins` and in system
  directories.
- OrbStack installs buildx as a symlink at `~/.docker/cli-plugins/docker-buildx`
  pointing to `/Applications/OrbStack.app/Contents/MacOS/xbin/docker-buildx`. Docker
  Desktop uses a similar per-user layout.
- Reproduced with the Docker CLI on OrbStack (Docker 29.8.2):
  `DOCKER_CONFIG=<empty dir> HOME=<same> docker buildx version` prints
  `unknown command: docker buildx`, and `docker build` prints the legacy-builder
  deprecation notice and rejects `--progress` (`unknown flag: --progress`).
- `internal/toolchain/build.go` passes `--progress plain`, and since `32f5440` the
  Node scanner Dockerfiles use `RUN --mount=type=secret`. Both need BuildKit, so
  embedded toolchain builds fail on such hosts. On Linux, where buildx is in a system
  plugin directory (for example `/usr/libexec/docker/cli-plugins`), they work.
- Not yet reproduced end-to-end through a real `vuelta fix`/`vuelta scan` run on
  macOS; the reproduction above uses the Docker CLI with the same environment.

## Findings

- Reproduced through a real `vuelta fix` (`acceptance/fix-smoke.sh`, darwin/arm64
  binary at `32f5440`, OrbStack, Docker 29.8.2). All lodash findings were skipped as
  `package_environment_unavailable`; stderr:
  `build embedded npm scanner 10.9.2 failed (toolchain_build_failed, unsupported_flag, exit 125): DEPRECATED: The legacy builder is deprecated ... unknown flag: --progress`.
- The egress proxy Dockerfile needs no BuildKit features, so its legacy build
  succeeded; only the Node scanner build failed.
- OrbStack's `xbin/docker`, `xbin/docker-buildx` and the `~/.docker/cli-plugins`
  link all resolve to one multi-call `docker-tools`. The Docker CLI starts a plugin
  through its `cli-plugins` entry, so a `docker-buildx` symlink straight to the
  canonical `docker-tools` works (checked manually with `docker buildx version` and a
  `--progress plain` build under an isolated `DOCKER_CONFIG`).

## Decision

Runtime discovery from compiled-in absolute paths (like `gitexec`), no config
schema change and no bootstrap step:

- `dockerexec` (`plugins.go`): if Docker's system plugin dirs already contain
  `docker-buildx`, nothing is exposed (Linux behavior unchanged). Otherwise, on
  darwin only, check in order the OrbStack bundle, Docker Desktop bundle and
  `/opt/homebrew/lib/docker/cli-plugins`. The first candidate that verifies like the
  Docker CLI (symlinks resolved, regular executable, no group/other write, owner
  root or current user) is linked as the only entry of
  `$DOCKER_CONFIG/cli-plugins`. Unsafe candidates are skipped. The plugin is
  re-checked (same inode/mode/size/mtime) before every command. `config.json` stays
  `{}`; `~/.docker` is never read.
- `toolchain`: before an embedded scanner build, run `docker buildx version`; on
  failure return `BuildError` kind `toolchain_buildkit_unavailable` (partial result,
  CLI hint names the supported locations). No legacy fallback.

## Non-goals

- No inheriting the user's `~/.docker/config.json`, credential helpers, contexts or
  proxy settings.
- No dropping `--progress` or the BuildKit secret to support the legacy builder.

## Invariants

- The Docker config used by Vuelta stays isolated and credential-free.
- Any plugin binary Vuelta lets the CLI run is selected explicitly and verified the
  same way as the Docker executable itself (absolute path, safe ownership and
  permissions, no implicit search of user-writable locations).
- Hosts where BuildKit already works keep their current behavior.

## Implementation Steps

1. Confirm the failure through a real `vuelta fix` run on macOS/OrbStack and record
   the user-facing error.
2. Choose how buildx is made available, for example:
   - discover and verify a buildx plugin path during `vuelta environment bootstrap`,
     and expose only that one binary via the isolated config's
     `cli-plugins` directory or `cliPluginsExtraDirs`; or
   - when BuildKit is unavailable, fail with a clear, classified error.
3. Add tests for plugin path verification and for builder detection.
4. Document the requirement in the app README.

## Definition Of Done

- [x] On macOS with OrbStack, embedded Node scanner builds run through BuildKit
  under Vuelta's isolated Docker config. `acceptance/fix-smoke.sh` passes with the
  fixed darwin binary (lodash fixed, read-only rescan clean).
- [x] No user credentials, contexts or proxy settings reach Vuelta's Docker
  invocations: `config.json` stays `{}`, only the plugin binary is linked.
- [x] If BuildKit is unavailable, the error says so clearly
  (`toolchain_buildkit_unavailable`, unit-tested; not forced on a real host).
- [x] Repo gates (`test`, `lint`, `race`, `build`) pass.

Not verified: Docker Desktop and Homebrew candidate paths (not installed on the
test host). Pre-existing, unrelated: `GOOS=windows go vet ./internal/dockerexec`
fails on `validateExpectedIdentity`, which exists only in `endpoint_unix.go`.

## Related

- `docs/done/long/03-12-26-app-toolchain-build-forced-pull.md`

[Short summary](../short/06-12-26-app-isolated-docker-config-hides-buildx.md)
