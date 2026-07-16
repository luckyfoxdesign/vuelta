---
type: task
status: todo
project: app
created: 2026-07-16
area:
  - architecture
  - security
related_code:
  - app/internal/gitexec
  - app/internal/gitops/gitops.go
  - app/internal/scanner/scanner.go
  - app/internal/sandbox/sandbox.go
  - app/internal/tasks/tasks.go
  - app/internal/deployworker/tag.go
  - app/internal/githubalerts/githubalerts.go
  - app/internal/vulnscan/vulnscan.go
  - app/internal/configinit/init.go
  - app/cmd/vuelta
related_docs:
  - docs/wip/16-07-26-app-harden-git-process-boundary.md
source:
  kind: discussion
---

# Migrate Git Backend To A Library

**Status:** todo, not started

## Goal

Заменить production-вызовы Git CLI и `internal/gitexec` на отдельную библиотечную repository subsystem без запуска Git child processes. Основной кандидат — актуальная стабильная версия `go-git`; `libgit2/git2go` допустим только при документированном compatibility blocker, который оправдывает CGO/native dependency.

## Context

Hardened CLI executor закрыл немедленную process-boundary уязвимость, но поддержка Git policy остаётся распределённой между scan, sandbox, update, task и deploy flows. Библиотечный backend должен убрать зависимость от `PATH`, Git environment/config execution semantics, hooks/helpers и nested upload/receive processes, сохранив transport authentication, immutable-tree commit flow и signed deploy tags.

Это архитектурная миграция, а не замена `exec.Command` один-в-один. Публичная внутренняя граница должна описывать domain operations (`Inspect`, `Materialize`, `FetchBase`, `CommitTree`, `Push`, `CreateTag`, `VerifyTag`), а не принимать произвольный Git argv.

## Implementation Steps

1. Составить compatibility matrix для текущих flows: SHA-1/SHA-256 repositories, bare mirrors, literal worktree inspection, odd UTF-8 paths, HTTPS/SSH-agent/file transports, remote/ref validation, signed annotated tags и cancellation/output bounds.
2. Проверить актуальную стабильную версию `go-git`, advisories и поддержку обязательных сценариев; зафиксировать выбор backend и residual limitations в architecture decision.
3. Создать `internal/repository` с узким domain-oriented interface и библиотечным backend; запретить generic `Run(args...)` API.
4. Перевести scanner, sandbox/materialization, gitops commit/push, GitHub remote resolution, vulnerability policy tracking, config init, deploy tasks и tag worker на новую subsystem.
5. Реализовать literal no-filter tree inspection и immutable commit construction через library object/index APIs; не загружать и не исполнять repo-defined hooks, filters, diff drivers или helpers.
6. Реализовать allowlisted transport/auth policy и строгую remote/ref/refspec validation до I/O. Credentials должны передаваться только через explicit credential provider, без чтения repo/global credential helpers.
7. Перенести создание и проверку signed tags в явный signer/verifier interface. Если подпись требует отдельного процесса, он не должен быть Git CLI, обязан использовать approved absolute signer и иметь собственную documented boundary.
8. Удалить `internal/gitexec`, runtime-проверку наличия Git binary и все production `exec.Command*(..., "git", ...)`; обновить fixtures, project map и architecture docs.

## Definition Of Done

- [ ] Production binary не запускает Git CLI и не требует установленный `git` для scan/update/task/deploy flows.
- [ ] `internal/gitexec` удалён; Git operations доступны только через domain-oriented `internal/repository` API.
- [ ] Repo-local/system/global Git config, hooks, filters, helpers и hostile Git environment не являются execution surface.
- [ ] Fetch/push поддерживают только явно разрешённые transports и explicit credential providers; unsafe URL/remote/ref fail closed до network or filesystem transport access.
- [ ] Literal tree inspection, sandbox materialization, allowlisted immutable commit и финальная NUL-safe changed-path validation сохраняют текущие security invariants.
- [ ] Signed deploy tag creation/verification и trusted fingerprint checks сохраняют authentication guarantees.
- [ ] Existing normal-repository behavior сохранён на Linux/macOS, включая SSH agent, HTTPS и bare mirror flows.
- [ ] Primary test suite не зависит от system Git для создания fixtures или выполнения acceptance flows.
- [ ] Dependency version, advisories, compatibility limitations и upgrade policy документированы.

## Regression Tests

- Repository с hook, fsmonitor, external diff и clean/smudge filter marker: ни один marker не создаётся при inspect/materialize/commit.
- Hostile `PATH`, `GIT_CONFIG_*`, `GIT_SSH*`, `GIT_ASKPASS` и global config не влияют на library backend.
- Unsafe `ext`, `git`, credential-bearing URL, option-like remote/ref и invalid refspec отклоняются до transport call; fake transport подтверждает отсутствие I/O.
- In-memory/file-backed integration покрывает fetch, concurrent base drift, immutable commit, review/direct branch push и bare mirror tag delivery без Git CLI.
- Signed tag fixtures покрывают valid, wrong fingerprint, wrong target, malformed payload и unavailable signer/verifier.
- Odd filename, symlink, deletion, rename, mode change, staged-index drift и post-policy mutation продолжают fail closed.
- Acceptance test запускает production flows в image/environment без Git executable.

## Migration Safety

- Сначала добавить library backend и parity/security suite, затем переключить call sites; удалять `gitexec` только после прохождения matrix.
- Не ослаблять текущие invariants ради library compatibility. Неподдерживаемый repository feature должен fail closed с понятной ошибкой.
- Не добавлять CGO/native dependency без отдельного обоснования влияния на Docker-only build, darwin/arm64 и linux/amd64 artifacts.

## Traceability

`16-07-26-app-migrate-git-backend-to-library` → hardened CLI boundary replacement → `internal/repository` → no production Git child process.
