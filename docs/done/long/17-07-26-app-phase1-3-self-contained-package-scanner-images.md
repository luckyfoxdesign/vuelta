---
type: done_long
status: done
project: app
created: 2026-07-17
area:
  - scanning
  - containers
  - security
  - compatibility
related_code:
  - app/cmd/vuelta/scan.go
  - app/internal/toolchain/build.go
  - app/internal/toolchain/defaults.go
  - app/internal/updater/updater.go
  - app/internal/updater/snapshot.go
  - app/internal/configinit/images.go
  - app/scanner-images/README.md
  - app/compose.yml
  - app/Dockerfile
related_docs:
  - docs/product/architecture/app-boundaries-and-trust-model.md
  - docs/done/long/19-07-26-app-phase1-2-adaptive-toolchain-resolution.md
  - docs/done/long/17-07-26-app-minimal-scan-input-contexts.md
  - docs/done/long/17-07-26-app-node-bun-and-pip-tools-scan-gaps.md
  - docs/done/long/17-07-26-app-real-engine-scan-acceptance-matrix.md
source:
  kind: observation
---

**Commits:**
- app `2782464` — "feat: validate self-contained scanner images"

# Build self-contained package scanner images

**Status:** done — all six Dockerfiles exist and build; four
profiles (npm, pnpm, poetry, uv) are verified end-to-end against real tools
under `--read-only`/`noexec`/non-root on Docker Desktop macOS arm64. bun and
pip-tools have separate, unresolved scanning-strategy gaps (see
`17-07-26-app-node-bun-and-pip-tools-scan-gaps.md`) and are not part of "done"
here.
**Order:** фаза 1, шаг 3 — идёт параллельно шагу 2, поставляет Dockerfile-вход для
`19-07-26-app-phase1-2-adaptive-toolchain-resolution`.
**Last checked:** 2026-07-19

**Scope narrowed 2026-07-19** per
`docs/product/architecture/app-boundaries-and-trust-model.md`: images are
built locally on demand and pinned by local image ID — no released registry,
no multi-platform push, no digests in `config.example.yaml`. The Dockerfiles
themselves become embedded build inputs for
`19-07-26-app-phase1-2-adaptive-toolchain-resolution.md`.

## Goal

Сделать container package discovery воспроизводимым и совместимым с hardened
runtime: scanner tools устанавливаются при сборке exact-pinned image, работают
от известного non-root user и не скачивают executable code во время scan.

## Context

На живом npm-проекте текущая команда
`npx npm-check-updates@17.1.16 --jsonUpgraded --cooldown ...` последовательно
обнаружила три несовместимости:

- `npx` скачивает shim в `/tmp`, но Vuelta монтирует `/tmp` с `noexec`;
- hardcoded UID `65532` отсутствует в официальном Node image, из-за чего
  `os.userInfo()` возвращает `ENOENT`;
- pinned `npm-check-updates@17.1.16` не поддерживает `--cooldown`.

Ослаблять root filesystem, делать `/tmp` исполняемым или запускать scanner от
root нельзя. Runtime download через `npx` также противоречит воспроизводимости и
увеличивает supply-chain surface.

## Progress (2026-07-17)

Built and locally verified (Docker Desktop macOS arm64, local registry, real
tools — not fake Docker):

- `scanner-images/node-ncu.Dockerfile` (npm), `node-pnpm.Dockerfile`,
  `python-poetry.Dockerfile`, `python-uv.Dockerfile`: exact-pinned tool
  install at build time, known non-root passwd user (`10001:10001`), no
  runtime download, pass full `scan → snapshot → update --dry-run` under
  `--read-only` + `noexec` tmpfs + the mandatory egress proxy.
- `scanner-images/bun-ncu.Dockerfile` (`1000:1000`, Bun's own user) builds and
  runs, but `ncu`'s bundled HTTP client is incompatible with the mandatory
  egress proxy under Bun's runtime — see
  `17-07-26-app-node-bun-and-pip-tools-scan-gaps.md`.
- `scanner-images/python-pip-tools.Dockerfile` builds and runs, but the
  chosen scanner command (`pip list --outdated`) reports on the image's own
  installed packages, not the project's pinned dependencies — same follow-up
  doc.
- Found and fixed two real, build-breaking bugs in `python-uv.Dockerfile`
  (an `ARG` declared in the wrong stage scope; a `grep -Fx` version check
  that could never match real `uv --version` output).
- All four working profiles' images exist only in a local registry
  (`127.0.0.1:...`) built for this verification pass. Under the narrowed
  scope this is fine: the remaining work is wiring these Dockerfiles into the
  local on-demand build path
  (`19-07-26-app-phase1-2-adaptive-toolchain-resolution.md`) and closing the bun /
  pip-tools strategy gaps — not releasing images to a registry.

## Completion (2026-07-19)

- Adaptive resolution now embeds every scanner build input, builds the selected
  default locally with `--pull`, caches it by a versioned content hash, and
  persists only the immutable local image ID in the resolved profile/snapshot.
- A new image is inspected and smoke-tested before its cache tag is published:
  exact image ID, OS/architecture, numeric user, hardened network-free
  read-only startup, `noexec` `/tmp`, and exact scanner version are mandatory.
  Cached images are not reprobed during every live scan.
- Release-age scan stages now report explicit `verified`, `unverified`, or
  `failed` outcomes when a gate is requested. Unsupported capabilities remain
  fail-open for read-only scan but are visible as `unverified`, warn the
  operator, and remain fail-closed at update unless explicitly authorized.
- `scanner-images/README.md` documents the controlled refresh review for base
  image digests/platforms, tool versions, advisories, hardened startup, and
  the real registry-command acceptance matrix.
- Docker verification passed: full tests, race tests, and lint. The earlier
  real-engine pass remains the command/network acceptance evidence for npm,
  pnpm, Poetry, and uv; this pass had no external acceptance matrix or local
  cache images to rerun it against.

## Implementation Steps

1. Создать отдельные scanner images/profiles для npm, pnpm, bun и Python
   managers. Runtime, package manager и scanner tools устанавливаются exact
   versions на build time; образ собирается локально on demand и пин-ится
   локальным image ID (см. adaptive-toolchain-resolution).
2. Добавить внутри image известного non-root пользователя с passwd entry и
   фиксированными writable cache paths. Vuelta использует user, объявленного
   capability profile, а не универсальный UID без проверки.
3. Запускать установленный scanner binary напрямую (`ncu`, `pnpm`, etc.), без
   `npx`/`bunx` download и без shell composition.
4. Сохранить `--read-only`, `cap_drop: ALL`, `no-new-privileges`, resource
   limits, internal egress network и `noexec` tmpfs. Writable paths должны быть
   минимальными и tool-specific.
5. Согласовать release-age gate с exact tool version. Если tool не умеет
   проверять возраст, реализовать bounded registry metadata verifier в Vuelta;
   никогда не отмечать age gate verified после ignored/unknown flag.
6. Проверять scanner startup/capabilities (`--version` и supported feature
   contract) при controlled image refresh, а не при каждом live scan.
7. Документировать provenance, build inputs, digest refresh и supported runtime
   profiles. Scanner image не получает project credentials или Docker socket.

## Definition Of Done

- [x] npm candidate scan проходит с read-only rootfs и `noexec` tmpfs без
  runtime package download. *(verified 2026-07-17 for npm, pnpm, poetry, uv)*
- [x] Scanner process работает от существующего non-root user и вызовы
  `os.userInfo()`/home/cache APIs успешны. *(same four profiles)*
- [x] Exact pinned NCU version принимает используемые flags; unsupported flag
  выявляется acceptance test до release. *(npm/ncu 22.2.9, verified)*
- [x] Release-age result имеет `verified|unverified|failed` semantics и не может
  молча деградировать. *(unit-covered; unsupported capability is surfaced as
  `unverified`, scanner/toolchain failure as `failed`)*
- [x] Node runtime выбирается по детектированным constraints проекта, а не
  один global Node image. *(implemented by adaptive toolchain resolution)*
- [x] npm, pnpm и поддерживаемые Python managers имеют одинаковый documented
  container security baseline. *(npm/pnpm/poetry/uv; bun and pip-tools are
  outside this task's narrowed completion set)*
- [x] Image refresh проверяет local image ID, platform, non-root user и tool
  version before cache publication; advisory/provenance review and the real
  registry-command smoke matrix are documented controlled-refresh steps.
- [x] Каждый рабочий Dockerfile подключён как embedded build input к
  локальной on-demand сборке; никакой released registry и никаких digest'ов
  в `config.example.yaml` не требуется.

## Regression Tests

- Реальный pinned image запускает candidate scan при `--read-only` и `noexec`.
- Отсутствующий passwd user, writable root requirement, runtime download и
  unsupported feature flag делают profile build/validation красным.
- Network test доказывает, что scanner обращается только к allowlisted registry
  через egress proxy и не читает project package-manager config без opt-in.

## Related

- Boundaries decision: `docs/product/architecture/app-boundaries-and-trust-model.md`
- Profile resolution: `19-07-26-app-phase1-2-adaptive-toolchain-resolution.md`
- Minimal inputs: `17-07-26-app-minimal-scan-input-contexts.md`

[Short summary](../short/17-07-26-app-phase1-3-self-contained-package-scanner-images.md)
