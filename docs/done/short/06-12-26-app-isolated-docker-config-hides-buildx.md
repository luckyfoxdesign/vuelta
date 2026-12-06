---
type: done_short
status: done
project: app
created: 2026-12-06
---

# Isolated Docker config hides user-installed buildx, so embedded image builds fall back to the legacy builder

**Commits:**
- app `c579081` — "fix: expose a verified buildx plugin to the isolated Docker config"

## What Changed

- Reproduced through a real `vuelta fix` on OrbStack: the Node scanner build ran on
  the legacy builder and failed (`unknown flag: --progress`), so all findings were
  skipped as `package_environment_unavailable`.
- `dockerexec` exposes one verified buildx plugin as the only entry of the isolated
  `$DOCKER_CONFIG/cli-plugins`, only when Docker's system plugin dirs have none and
  only from fixed macOS paths (OrbStack bundle, Docker Desktop bundle,
  `/opt/homebrew/lib/docker/cli-plugins`). It is verified like the Docker CLI and
  re-checked before every command; `config.json` stays `{}`, `~/.docker` is never
  read. Linux behavior is unchanged.
- Scanner builds probe `docker buildx version` first and fail as
  `toolchain_buildkit_unavailable` (partial result, clear hint) instead of falling
  back to the legacy builder.
- Gates test/lint/race/build green; `acceptance/fix-smoke.sh` passes on OrbStack.
  Docker Desktop and Homebrew paths not verified on a real host.

---
[Full plan](../long/06-12-26-app-isolated-docker-config-hides-buildx.md)
