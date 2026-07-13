**Commits:**
- app `e7b6f9f` — "feat: bootstrap vuelta app"

---
type: task
status: done
project: app
created: 2026-07-13
area:
  - scope
---

# ТЗ: vuelta — часть E. Цель, границы и критерии приёмки

Часть общего ТЗ на `vuelta` (см. [[Related]]). Задаёт общую цель и объём инструмента, ограничения MVP и критерии приёмки — они применяются ко всем остальным частям (A–G) целиком.

## 1. Цель

Консольная утилита + фоновый планировщик, которые периодически проходят **исключительно по явно перечисленным `workspaces[].path` локальных git-репозиториев**, обновляют версии зависимостей, фиксируют их (lock-файлы), прогоняют тесты в изолированном Docker-окружении и при успехе коммитят и пушат изменения в review-ветку по умолчанию. CVE-проверка и read-only GitHub Dependabot alerts — обязательные security-gates для настроенных источников. После protected merge создаётся candidate на production deploy, который применяет ровно протестированный immutable artifact digest и умеет rollback.

Инструмент работает **полностью локально**, без привязки к GitHub Actions/GitLab CI или конкретному git-хостингу. Git используется только как транспорт (push/pull).

Ключевое ограничение рабочего процесса: **установка и обновление зависимостей выполняются исключительно в Docker-контейнерах** (часть A, раздел 6). На хосте пакетные менеджеры не запускаются вообще — локально меняются только файлы фиксации версий (lock-файлы, `Dockerfile`).

## 2. Не входит в объём (Non-goals)

- UI/дашборд. Статус — только через логи + опциональные webhook-уведомления.
- Оркестрация множества серверов, blue-green деплой и т.п.
- Поддержка систем сборки за пределами перечисленных в части A, раздел 6.

## 12. Ограничения MVP

- Обработка воркспейсов последовательная, не параллельная (упрощает логи и снижает нагрузку на Docker при большом числе проектов; параллелизм — возможное расширение).
- Апдейт-команды всегда исполняются в disposable Docker sandbox; варианта «на хосте» нет даже как опции конфига. Исходное дерево, `.git`, ignored/untracked-файлы и секреты в sandbox не монтируются.
- Автофикс — максимум одна попытка на проект за прогон; его результат уходит только в отдельную ревью-ветку (часть C), автопуш в основную ветку — только для чистых lock-file апдейтов.
- Нет retry-логики на сетевые сбои (git fetch/push) — просто явная ошибка в лог, проект пропускается до следующего прогона.
- GitHub Dependabot alerts интегрируются только read-only; отсутствие токена допускается для public repo. Для private repo минимальный fine-grained доступ — `Dependabot alerts: read`.
- Production worker поддерживает один сервер и один project adapter за раз; blue-green, multi-region и автоматические database migrations не входят в MVP.

## 16. Критерии приёмки

1. `vuelta run` на тестовом наборе из 2-3 фиктивных проектов (python+poetry, node+pnpm, docker) корректно проходит весь пайплайн: fetch → baseline scan/alerts → update → post-scan → test в sandbox → commit → push в review-ветку. Команды апдейта исполняются в контейнерах, а исходное дерево и секреты не доступны sandbox.
2. Проект с намеренно падающим после апдейта тестом и `autofix.enabled: false` удаляет sandbox, не создаёт commit и отправляет уведомление о провале.
3. Апдейт, добавляющий CVE critical-уровня (смоделировать через тестовый пакет с известной уязвимостью), блокируется при `vuln_scan.enabled: true`; sandbox удаляется, commit не создаётся.
4. `vuelta config validate` корректно отлавливает: несуществующий путь, отсутствие git-репозитория, некорректный `stack`; предупреждает о правах конфига, отличных от `0600`.
5. Бинарник собирается кросс-платформенно под `darwin/arm64` и `linux/amd64` одной командой (`Makefile` с целями `build-mac`, `build-linux`).
6. Юнит- и интеграционные тесты покрывают `config`, `updater`, `gitops`, `tasks`, `githubalerts`, sandbox policy и production worker.
7. `README.md` содержит установку, пример `config.yaml`, launchd/systemd, требования к `docker-compose.test.yml`, GitHub token scope, registry policy, review/merge flow и модель доверия deploy-кандидата.
8. Проект с падающим тестом и `autofix.enabled: true` (`claude_bin` замокан скриптом, «чинящим» тест): изменения уходят в ветку `vuelta/autofix/...`, основная ветка не тронута, deploy-задача не создана. Провальный сценарий автофикса — полный откат, включая созданные автофиксом untracked-файлы.
9. Existing high/critical CVE в baseline не блокирует апдейт, который уменьшает риск; новый либо ухудшенный high/critical finding, устаревшая база сканера и обязательная ошибка GitHub API блокируют commit. Исключение с истёкшим сроком тоже блокирует.
10. Private GitHub repo с fine-grained `Dependabot alerts: read` получает и сопоставляет paginated open alerts; token никогда не попадает в Docker, лог или уведомление.
11. Malicious install script и запрещённый test compose не получают `.env`/`.git`/Docker socket/host mount и не могут изменить файл вне allowlist. После любой ошибки и `--dry-run` sandbox удалён, пользовательский репозиторий не менялся.
12. Deploy worker применяет exact signed candidate/image digest; failed readiness/health/smoke check приводит к автоматическому rollback на предыдущий digest и уведомлению. Поддельный tag/manifest/digest не запускает deploy.
13. Runner не открывает и не изменяет репозитории, расположенные рядом с указанным `workspaces[].path`; неизвестный путь, `..` или symlink за пределы проекта отклоняется.
14. Для Docker-проекта обновлённые base image digests и финальный runtime image scan'ятся по exact digest/platform; новое high/critical finding в OS package или runtime dependency блокирует commit/deploy candidate.

## 17. Возможные расширения (вне MVP, зафиксировать в README как roadmap)

- Параллельный обход воркспейсов с ограничением конкурентности.
- Поддержка Go/Rust стека проектов в `updater` (`go get -u`, `cargo update`).
- Веб-дашборд (простой HTTP-сервер + статика) для просмотра истории прогонов — только по явному запросу, не в MVP.

## Definition Of Done

- [x] Part A реализована (стек, архитектура, конфиг, апдейтеры)
- [x] Part B реализована (основной пайплайн, тесты в Docker)
- [x] Part C реализована (автофикс, CVE-скан, требования безопасности)
- [x] Part D реализована (deploy-задача, уведомления, CLI, планировщик, логи)
- [x] Part F реализована (изолированный runner и compose policy)
- [x] Part G реализована (production deploy worker и rollback)
- [x] Part H реализована (fixtures и моки для приёмки)
- [x] Part I реализована (bootstrap `app/`, сборка, egress-policy, runbook)
- [x] Критерии приёмки 1–14 выше выполнены

## Related

- Part A: `docs/backlog/todo/13-07-26-app-init-a-core.md`
- Part B: `docs/backlog/todo/13-07-26-app-init-b-pipeline.md`
- Part C: `docs/backlog/todo/13-07-26-app-init-c-safety.md`
- Part D: `docs/backlog/todo/13-07-26-app-init-d-deploy-notify.md`
- Part F: `docs/backlog/todo/13-07-26-app-init-f-runner-isolation.md`
- Part G: `docs/backlog/todo/13-07-26-app-init-g-production-deploy.md`
- Part H: `docs/backlog/todo/13-07-26-app-init-h-test-fixtures.md`
- Part I: `docs/backlog/todo/13-07-26-app-init-i-local-bootstrap.md`

[Short summary](../short/13-07-26-app-init-e-acceptance.md)
