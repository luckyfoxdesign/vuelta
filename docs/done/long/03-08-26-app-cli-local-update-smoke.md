---
type: done_long
status: done
project: app
created: 2026-08-03
area:
  - automation
  - local-update
  - cli
  - real-engine-acceptance
related_code:
  - app/scripts/local-update-smoke.sh
  - app/acceptance/realengine_test.go
  - app/cmd/vuelta/project_verify.go
  - app/cmd/vuelta/update.go
  - app/internal/toolchain
  - app/internal/updater
source:
  kind: observation
---

**Commits:**
- app `1f65b1e` — "fix: harden CLI-only local update flow"

# CLI-only local update smoke: результат и найденные проблемы

## Цель

Зафиксировать воспроизводимый CLI-only first-run путь до успешного
`update local --dry-run`, закрыть найденные им production-дефекты и добавить
regression-проверки для приватной диагностики и явного Docker endpoint.

## Результат

Полный first-run путь до успешного `update local --dry-run` проверен на
временном npm Git-проекте через production CLI и настоящий Docker Desktop без
prompts и ручного редактирования:

1. `config init --no-input`;
2. `environment bootstrap --socket ... --yes --no-input`;
3. первый `scan --only packages --json --no-input` и project-local onboarding;
4. `project verify init`;
5. `project verify approve --yes --no-input`;
6. повторный scan с созданием snapshot;
7. `update local --snapshot ... --dry-run --yes --json --no-input`;
8. проверка чистого исходного worktree после dry-run.

Автоматизация запускается одной командой:

```bash
cd app
VUELTA_DOCKER_SOCKET=/absolute/path/to/docker.sock \
  scripts/local-update-smoke.sh
```

Успешный контрольный прогон на Docker Desktop `linux/arm64` завершён
2026-08-03. Source fixture только копируется во временный Git-репозиторий;
после dry-run его временный worktree остаётся чистым, а update выполняется в
disposable sandbox.

## Исправленные production-дефекты

### 1. `project verify init` не использовал trusted Docker endpoint

Команда обращалась к `docker manifest inspect`, но не загружала machine config
и не вызывала конфигурацию hardened Docker boundary. Unit-тесты не замечали
проблему, потому что подменяли digest resolver.

Исправлено: команда принимает глобальный `--config` или default config,
валидирует его и использует только bootstrap-одобренный Docker endpoint.

### 2. Snapshot embedded toolchain был невалиден в следующем CLI-процессе

Scan сохранял локальный content-addressed image ID embedded scanner, а update
повторно строил side-effect-free identity без этого ID. Свежий snapshot сразу
отклонялся как `toolchain profile changed`; кроме того, updater не получал
точный scanner profile из snapshot.

Исправлено: update восстанавливает и перепроверяет exact snapshot profile,
проверяет наличие локального image ID и использует тот же profile для candidate
recheck и mutation.

### 3. Multi-platform verification image получал digest другой архитектуры

Старый parser выбирал первый descriptor из `docker manifest inspect
--verbose`. Для multi-platform Node image это мог быть `linux/amd64`, даже
когда Compose явно требовал `linux/arm64`; контейнер не создавался.

Исправлено: генерация, refresh и stale-image check выбирают digest по точному
`os/architecture` из validated Compose/toolchain platform и fail closed, если
descriptor отсутствует.

### 4. Pipeline терял локальную причину сбоя

Public JSON намеренно возвращал только безопасную стадию (`update`,
`verification failed`), но обещанная подробность не сохранялась даже в
protected local log. Диагностика updater container также теряла уже bounded
combined output.

Исправлено: bounded/redacted detail сохраняется только в private log; он не
попадает в JSON, scheduler output или notifications. Verification output при
failure сохраняется по тому же правилу.

## Ошибки самого smoke harness

- В первой версии `TMPDIR` test-контейнера не совпадал с host-visible bind
  root. Docker daemon видел пустой sandbox и `ncu` сообщал `No package.json`.
  Harness теперь использует один и тот же абсолютный bind path с обеих сторон.
- Verification commit сначала не отправлялся в локальный bare `origin`, хотя
  production pipeline правильно строит sandbox от fetched remote base.
  Fixture теперь синхронизирует только свой временный local remote.
- Первый test script (`node -e process.exit(0)`) был невалиден при выполнении
  npm через shell без кавычек. Fixture использует `node --version`.
- Cleanup принимал только стандартный префикс real-engine root; отдельный
  smoke использовал другой. Префикс унифицирован.

## Оставшиеся ограничения и непроверенные случаи

- Это безопасный fixture smoke, а не прогон на реальном пользовательском
  проекте. Реальный проект может иметь неоднозначные scripts, monorepo,
  private registry, custom verification или несовместимый Compose contract.
- Проверена связка Node 22 + npm + Docker Desktop + `linux/arm64`. Отдельно не
  подтверждены pnpm, Poetry, uv, pip-tools, Linux Engine и `linux/amd64`.
- Проверен только `--dry-run`: durable commit, review-branch push и remote
  GitHub Actions workflow этим сценарием не выполняются.
- Smoke требует публичного доступа к Docker Hub и npm registry и потому не
  является offline/deterministic unit-тестом.
- Docker socket должен быть передан явно через `VUELTA_DOCKER_SOCKET`; ambient
  Docker context и credential-bearing Docker config намеренно не используются.
- Для нового реального проекта generated `.vuelta.yaml`, `.gitignore` и
  `compose.verify.yml` всё ещё должны попасть в его обычный review/commit flow.
  Smoke автоматически делает это только внутри временного fixture remote.

## Команда для повторной проверки

```bash
cd app
VUELTA_DOCKER_SOCKET=/absolute/path/to/docker.sock \
  scripts/local-update-smoke.sh
```

Success означает, что production binary прошёл проверяемый public CLI workflow,
вернул `dry_run`, выполнил generated verification profile и не оставил
изменений во временном fixture worktree.

## Definition of Done

- [x] CLI-only smoke воспроизводит first-run npm flow через production binary.
- [x] Найденные endpoint, snapshot, platform и diagnostic defects исправлены.
- [x] `VUELTA_DOCKER_SOCKET` обязателен и проверяется до запуска Compose.
- [x] Regression-тест доказывает, что private diagnostics остаются в защищённом
  локальном логе, bounded/redacted и отсутствуют в console/public result.
- [x] Docker test, race, lint и повторный real-engine smoke проходят.

## Verification

- `docker compose run --rm test` — passed.
- `docker compose run --rm race` — passed.
- `docker compose run --rm lint` — `0 issues`.
- Запуск smoke без `VUELTA_DOCKER_SOCKET` завершается до Compose с exit code 2.
- `scripts/local-update-smoke.sh` — passed на Docker Desktop `linux/arm64`;
  acceptance test завершился за 50.218s.

---
[Short summary](../short/03-08-26-app-cli-local-update-smoke.md)
