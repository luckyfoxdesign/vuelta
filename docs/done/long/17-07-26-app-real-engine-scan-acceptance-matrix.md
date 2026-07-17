---
type: task
status: done
project: app
created: 2026-07-17
area:
  - testing
  - acceptance
  - compatibility
  - containers
related_code:
  - app/internal/testfixture
  - app/internal/updater
  - app/internal/toolchain
  - app/internal/vulnscan
  - app/internal/egress
  - app/scanner-images
  - app/acceptance
  - app/cmd/vuelta
related_docs:
  - docs/runbook-local.md
  - docs/backlog/todo/17-07-26-app-toolchain-capability-profiles.md
  - docs/backlog/todo/17-07-26-app-self-contained-package-scanner-images.md
  - docs/backlog/todo/17-07-26-app-node-bun-and-pip-tools-scan-gaps.md
  - docs/backlog/todo/17-07-26-app-linux-engine-scan-smoke.md
source:
  kind: observation
---

**Commits:**
- app `9418fd3` — "feat: add toolchain capability profiles and self-contained scanner images"

# Add real-engine scan acceptance matrix

**Status:** done for scope — Docker Desktop macOS arm64 real-engine
acceptance harness is green end-to-end for node/pnpm, node/npm,
python/poetry, python/uv. Split out of scope, tracked separately:
Linux Docker Engine (`17-07-26-app-linux-engine-scan-smoke.md`), released
multi-platform registry digests (`17-07-26-app-self-contained-package-scanner-images.md`),
and node/bun + python/pip-tools scanning gaps
(`17-07-26-app-node-bun-and-pip-tools-scan-gaps.md`).

## Goal

Закрыть разрыв между зелёными mock-based tests и реальным
`config init → project add → scan → snapshot → update --dry-run` для node/pnpm,
node/npm, python/poetry, python/uv на Docker Desktop macOS arm64 с локально
собранными scanner images. Linux Docker Engine, released registry digests и
node/bun + python/pip-tools остаются за пределами этой задачи — см. Status.

## Context

Tests, race, lint и build Vuelta прошли, но первый живой npm scan не смог
создать snapshot из-за Docker Desktop endpoint, `noexec`, UID и NCU flag
несовместимостей. Текущие fakes хорошо проверяют argv/policy, но не доказывают,
что pinned image действительно запускает exact tool с заявленными flags.

## Implementation progress

- Добавлены versioned toolchain capability profiles, deterministic resolver и
  snapshot identity/drift validation.
- Добавлены self-contained scanner Dockerfiles для npm, pnpm, bun, Poetry,
  uv и pip-tools, а также manual/networked real-engine harness.
- Docker Desktop macOS arm64 прошёл полный smoke на локально опубликованном
  exact digest `node22-pnpm9-arm64`: config validation, negative egress case,
  read-only scan, snapshot, profile-drift rejection, update dry-run, Compose
  verification и clean-worktree assertion.
- Реальный прогон выявил и закрыл compatibility gaps: Compose `platform`
  allowlist, deprecated `docker commit --pause`, pnpm exit code 1 с валидным
  JSON, shared nested-Docker `TMPDIR`, отсутствующий Compose plugin, чистый JSON
  stdout и snapshot IDs, начинающиеся с `-`.
- Локально собраны и опубликованы в local registry все шесть self-contained
  scanner images (npm, pnpm, bun, poetry, uv, pip-tools) и добавлены real
  fixtures (`node-npm-ok`, `node-bun-ok`, `py-uv-ok`, `py-pip-tools-ok`,
  `py-poetry-real-ok`). `py-poetry-ok`'s existing synthetic `poetry.lock`
  works for mocked/fake-docker unit tests only — the real `poetry` binary
  requires a full lock with a `[metadata]` section, so real-engine poetry
  cases use a separately generated `py-poetry-real-ok` fixture instead of
  replacing the shared fixture.
- Полный локальный прогон (macOS Docker Desktop arm64) нашёл и закрыл шесть
  новых real-tool compatibility gaps, ни один из которых был виден
  mocked/fake-docker unit tests:
  - `scanner-images/python-uv.Dockerfile`: `ARG BASE_IMAGE` was declared
    between the two `FROM` stages instead of before the first one, so Docker
    silently resolved the second stage's base image to blank.
  - Same file: `uv --version | grep -Fx "uv ${UV_VERSION}"` required an exact
    whole-line match, but `uv --version` prints a machine/target suffix, so
    the build-time verification could never pass.
  - `scripts/real-engine-acceptance.sh`: sharing `TMPDIR` between the host and
    container (needed so nested-Docker sandbox mounts resolve on both sides)
    also redirected the Go toolchain's own build work directory into the
    acceptance root, which then failed the harness's own allowlist cleanup
    check. Fixed with an explicit `GOTMPDIR=/tmp` for the `go test` process.
  - `acceptance/realengine_test.go`: cases run in parallel (`t.Parallel()`)
    but all shared one `$HOME`/`$XDG_CONFIG_HOME`, so they collided on
    Vuelta's global `~/.config/vuelta/vuelta.lock` during `update --dry-run`.
    Fixed with a per-case `XDG_CONFIG_HOME`.
  - `internal/updater/snapshot.go`: `pip list --outdated --format=json`
    appends a "new pip release available" notice after the JSON on the same
    stream Vuelta captures, breaking the strict parser. Added
    `--disable-pip-version-check`, and made `parsePackageCandidates` tolerant
    of incidental text around one JSON value (poetry also prints an
    informational "Creating virtualenv" / "Skipping virtualenv creation" line
    before its JSON on first run; this same fix covers it without needing a
    poetry-specific flag).
  - `internal/updater/snapshot.go`: `uv tree --outdated --format json` writes
    an updated `uv.lock` as a side effect of resolving, which fails under the
    mandatory read-only scan container (`Read-only file system`). Fixed with
    `--frozen`. The generic candidate-JSON walker also could not read uv's
    nested `resolution` dependency-graph shape (it assumes a flat
    `{name: {latest_version: ...}}` map, matching pnpm/ncu) and silently
    produced zero candidates; added a dedicated `collectUVCandidates`.
  - `internal/updater/snapshot.go` `plannedArgs`: both `poetry update <pkg>`
    and `uv lock --upgrade-package X==Y` respect an existing *exact* pin in
    the manifest instead of overriding it — poetry silently no-ops (`0
    updates`), uv fails closed (`unsatisfiable`). Since an exact pin is the
    common case (and is exactly what the discovered "current" version in a
    candidate implies), switched both to `poetry add`/`uv add
    package==target`, which rewrite the pin like `ncu -u` does for
    package.json. `uv add` additionally installs into a project-local
    `.venv` by default (unlike poetry, whose venv lives under `$HOME`,
    outside the sandbox); added `--no-sync` so the update stays a
    manifest/lock-only change.
- Two gaps found in this pass are **not** fixed and need dedicated follow-up,
  not a one-line patch — see `17-07-26-app-node-bun-and-pip-tools-scan-gaps.md`:
  - `node/bun`: `npm-check-updates` run under Bun's runtime fails against the
    mandatory egress proxy (`fetch() proxy.url must be a non-empty string`),
    reproducible even with explicit `npm_config_proxy`/`npm_config_https_proxy`
    set. Bun's own `bun outdated` has no stable machine-readable output mode.
  - `python/pip-tools`: `pip list --outdated` reports on packages actually
    installed in the scanner image (i.e. `pip` itself), not on the versions
    pinned in the project's `requirements.in`/`.txt`, since nothing from the
    project is installed during a read-only scan. It can currently produce a
    "ready" snapshot whose only candidate is the scanner's own `pip` version,
    unrelated to the scanned project.

## Implementation Steps

1. Добавить отдельный real-engine acceptance suite, который не подменяет
   быстрые unit tests и явно маркируется как networked/manual или scheduled.
2. Прогонять production binary и exact pinned images через настоящий internal
   egress proxy/network; не вызывать fake Docker runner на happy path.
3. Покрыть Docker Desktop macOS arm64 с explicit approved endpoint/context.
   Linux Docker Engine — `17-07-26-app-linux-engine-scan-smoke.md`.
4. Покрыть capability matrix для node/pnpm, node/npm, python/poetry,
   python/uv. Каждый profile выполняет настоящий scanner command, парсинг
   результата и snapshot creation. node/bun и python/pip-tools —
   `17-07-26-app-node-bun-and-pip-tools-scan-gaps.md`.
5. Добавить negative cases: unsupported runtime/lock format, missing profile,
   stale tool capability, unavailable proxy/network, wrong platform и scanner
   non-zero exit.
6. Проверять весь read-only contract: live fixture Git tree остаётся чистым,
   секретные sentinel files не монтируются, snapshot содержит profile/input
   identity, containers/tmp contexts очищаются.
7. Зафиксировать reproducible invocation и expected external prerequisites в
   `docs/runbook-local.md`; CI/nightly не использует developer credentials.

## Definition Of Done

- [x] Один documented command (`scripts/real-engine-acceptance.sh`)
  выполняет real scan и создаёт valid snapshot для node/pnpm, node/npm,
  python/poetry, python/uv. node/bun и python/pip-tools —
  `17-07-26-app-node-bun-and-pip-tools-scan-gaps.md`.
- [x] Docker Desktop macOS имеет успешный smoke path. Linux Engine —
  `17-07-26-app-linux-engine-scan-smoke.md`.
- [x] Suite ловит `noexec`, nonexistent UID, unsupported flag и endpoint/context
  regressions до release.
- [x] Live fixture worktrees остаются clean; scanner не получает secret-like
  sentinel files или host credentials.
- [x] Test reports различают infrastructure, compatibility, scanner и parsing
  failures.
- [x] Networked suite отделён от deterministic offline unit suite и имеет
  bounded timeouts/cleanup.

## Related

- Runtime profiles: `17-07-26-app-toolchain-capability-profiles.md`
- Scanner images, released registry digests: `17-07-26-app-self-contained-package-scanner-images.md`
- Docker endpoint: `security/16-07-26-app-docker-context-identity.md`
- Remaining bun/pip-tools gaps: `17-07-26-app-node-bun-and-pip-tools-scan-gaps.md`
- Linux Docker Engine smoke: `17-07-26-app-linux-engine-scan-smoke.md`

[Short summary](../short/17-07-26-app-real-engine-scan-acceptance-matrix.md)
