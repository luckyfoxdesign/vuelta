---
type: task
status: todo
project: app
created: 2026-07-17
area:
  - scanning
  - containers
  - security
  - compatibility
related_code:
  - app/internal/updater/updater.go
  - app/internal/updater/snapshot.go
  - app/internal/configinit/images.go
  - app/compose.yml
  - app/Dockerfile
related_docs:
  - docs/backlog/todo/17-07-26-app-toolchain-capability-profiles.md
  - docs/backlog/todo/17-07-26-app-minimal-scan-input-contexts.md
  - docs/backlog/todo/17-07-26-app-node-bun-and-pip-tools-scan-gaps.md
  - docs/done/long/17-07-26-app-real-engine-scan-acceptance-matrix.md
source:
  kind: observation
---

# Build self-contained package scanner images

**Status:** todo, in progress — all six Dockerfiles exist and build; four
profiles (npm, pnpm, poetry, uv) are verified end-to-end against real tools
under `--read-only`/`noexec`/non-root on Docker Desktop macOS arm64, but only
against a local registry, not a released one. bun and pip-tools have separate,
unresolved scanning-strategy gaps (see
`17-07-26-app-node-bun-and-pip-tools-scan-gaps.md`) and are not part of "done"
here.
**Last checked:** 2026-07-17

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
  (`127.0.0.1:...`) built for this verification pass. None has been built
  for both `linux/amd64` and `linux/arm64` and pushed to a real, released
  registry yet — that step, and updating `update.toolchain_profiles`/
  `config.example.yaml` with the resulting digests, is the remaining scope
  of this task.

## Implementation Steps

1. Создать отдельные scanner images/profiles для npm, pnpm, bun и Python
   managers. Runtime, package manager и scanner tools устанавливаются exact
   versions на build time; resulting multi-platform image pin-ится digest.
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
- [ ] Release-age result имеет `verified|unverified|failed` semantics и не может
  молча деградировать. *(not exercised this pass — `min_release_age_days` was
  0 in every verified case)*
- [ ] Node runtime выбирается через workspace capability profile, а не один
  global Node image. *(resolver supports it; `config init` default-selection
  behavior not re-verified — tracked with `17-07-26-app-toolchain-capability-profiles.md`)*
- [ ] npm, pnpm, bun и поддерживаемые Python managers имеют одинаковый
  documented container security baseline. *(true for npm/pnpm/poetry/uv; bun
  and pip-tools are not — see
  `17-07-26-app-node-bun-and-pip-tools-scan-gaps.md`)*
- [ ] Image refresh проверяет digest, platforms, tool versions, advisories и
  real command smoke test.
- [ ] Every profile's image is built for both `linux/amd64` and
  `linux/arm64`, pushed to a real, released registry (not a local one), and
  `update.toolchain_profiles`/`config.example.yaml` reference the resulting
  digest.

## Regression Tests

- Реальный pinned image запускает candidate scan при `--read-only` и `noexec`.
- Отсутствующий passwd user, writable root requirement, runtime download и
  unsupported feature flag делают profile build/validation красным.
- Network test доказывает, что scanner обращается только к allowlisted registry
  через egress proxy и не читает project package-manager config без opt-in.

## Related

- Profile selection: `17-07-26-app-toolchain-capability-profiles.md`
- Minimal inputs: `17-07-26-app-minimal-scan-input-contexts.md`

