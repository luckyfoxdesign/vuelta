---
type: task
status: todo
project: app
created: 2026-07-17
area:
  - architecture
  - configuration
  - compatibility
  - scanning
related_code:
  - app/internal/config
  - app/internal/configinit
  - app/internal/scanner
  - app/internal/updater
  - app/internal/updatesnapshot
  - app/cmd/vuelta
related_docs:
  - docs/backlog/todo/17-07-26-app-self-contained-package-scanner-images.md
  - docs/backlog/todo/17-07-26-app-real-engine-scan-acceptance-matrix.md
source:
  kind: observation
---

# Add workspace-specific toolchain capability profiles

**Status:** todo, not started
**Last checked:** 2026-07-17

## Goal

Убрать предположение, что всем проектам подходит один глобальный runtime и один
набор package-manager tools. Vuelta должна детерминированно выбирать совместимый
curated/pinned toolchain profile для каждого workspace либо fail closed с точным
описанием неподдерживаемого ограничения.

## Context

Живой scan `donutsvg` обнаружил `engines.node: 24.x`, тогда как `config init`
безусловно записал Node 22 image. В реальных проектах одновременно встречаются
разные Node/Python версии, npm lockfile formats, package-manager releases,
архитектуры и project-level constraints. Автоматический host fallback или
mutable image tag здесь недопустимы: совместимость должна обеспечиваться через
явный набор проверенных профилей.

Toolchain profile — это не только runtime version. Он связывает exact image
digest, platform, package-manager family/version, scanner tool/version,
поддерживаемые manifest/lock formats и реализуемые security gates. Identity
выбранного профиля должна входить в snapshot, чтобы update не мог использовать
другой toolchain после scan.

## Implementation Steps

1. Ввести versioned capability model для runtime, package manager, lock format,
   scanner tool, platform и поддерживаемых gates (`release_age`, project config,
   read-only discovery).
2. Без исполнения project code определять декларативные constraints из
   allowlisted файлов: `package.json` (`engines`, `packageManager`), lockfile
   metadata, `pyproject.toml` (`requires-python` и manager metadata) и явно
   выбранной platform.
3. Хранить curated profiles с exact image digests и exact tool versions.
   Поддержать несколько активных runtime families одновременно (как минимум
   Node 20/22/24 и актуальные поддерживаемые Python families), не используя
   mutable tags или host-installed tools.
4. Реализовать deterministic resolver: constraints проекта + operator policy →
   один профиль. Ambiguous, conflicting и unsupported constraints должны
   возвращать actionable diagnostic со списком обнаруженных требований и
   поддерживаемых профилей.
5. Добавить per-workspace override только в форме полностью валидированного
   profile reference или exact digest/tool versions. Произвольная command,
   image tag или автоматическое ослабление gate запрещены.
6. Записывать profile ID, runtime/tool versions, image digest, platform и
   capability markers в snapshot format. Update повторно разрешает профиль и
   отклоняет stale/incompatible snapshot до запуска container.
7. Обновить `config init`, `project add`, `config validate`, CLI help и local
   runbook: пользователь должен видеть выбранный профиль до первого scan.

## Definition Of Done

- [ ] Два workspace с разными поддерживаемыми Node/Python constraints могут
  сканироваться одним Vuelta config без ручной замены глобального image.
- [ ] Node 24 project никогда не запускается неявно в Node 22 profile.
- [ ] Runtime, package-manager, lock format, scanner tool и platform
  совместимость проверяются до Docker/container execution.
- [ ] Unsupported constraint завершается fail closed с actionable diagnostic,
  а не generic `docker command failed`.
- [ ] Все runtime images и tools exact-pinned; host fallback отсутствует.
- [ ] Snapshot связывает scan/update с одним capability profile и отклоняется
  при изменении profile catalog или workspace override.
- [ ] Config wizard показывает выбранный профиль и не выбирает несовместимый
  default только потому, что он глобально первый.
- [ ] Документация содержит supported-version matrix и процесс добавления,
  обновления и вывода profile из эксплуатации.

## Regression Tests

- Matrix tests: Node 20/22/24, npm lockfile v2/v3, npm/pnpm/bun и несколько
  поддерживаемых Python constraints.
- Conflicting `engines`/`packageManager`, unsupported major, malformed lock
  metadata и platform mismatch отклоняются до container call.
- Snapshot profile drift и digest/tool-version drift дают snapshot error.
- Host PATH, installed runtimes и ambient version managers не влияют на выбор.

## Related

- Scanner execution: `17-07-26-app-self-contained-package-scanner-images.md`
- Real compatibility evidence: `17-07-26-app-real-engine-scan-acceptance-matrix.md`
- Operator tooling to reduce manual profile setup:
  `17-07-26-app-toolchain-profile-suggest-command.md`,
  `17-07-26-app-toolchain-profile-build-command.md`

