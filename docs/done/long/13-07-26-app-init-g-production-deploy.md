---
type: task
status: done
project: app
created: 2026-07-13
area:
  - deploy
  - production
  - security
related_docs:
  - docs/backlog/todo/13-07-26-app-init-d-deploy-notify.md
  - docs/runbook-prod.md
related_code:
  - app/cmd/vuelta/main.go
  - app/config.example.yaml
  - app/deploy/vuelta-deploy-worker.service
  - app/deploy/vuelta-deploy-worker.timer
  - app/internal/config/config.go
  - app/internal/deployworker/compose.go
  - app/internal/deployworker/tag.go
  - app/internal/deployworker/verify.go
  - app/internal/deployworker/worker.go
  - app/internal/tasks/tasks.go
---

**Commits:**
- app — no commit: `app/` has no Git repository; at the user's direction its changes remain on disk as an uncommitted working folder.

# ТЗ: vuelta — часть G. Проверяемый production deploy и rollback

## Goal

Безопасно применить на сервере только тот dependency-апдейт и OCI-артефакт, которые прошли локальный security-gate и тесты, проверить работоспособность и автоматически вернуть предыдущую версию при неуспехе.

## Границы и контракт кандидата

`vuelta` создаёт candidate с `project`, `commit_sha`, immutable `image_digest`, `manifest_digest`, временем и уникальным id. Production worker принимает его через signed annotated git tag или защищённо доставленную очередь. Он не делает `git pull` целевой ветки и не пересобирает образ: скачивает только указанный digest из allowlisted registry.

Перед созданием кандидата pipeline обязан собрать production OCI image из проверенного commit, закрепить digest, прогнать security scan именно этого digest и каждого обновлённого base-image digest для целевой platform, сохранить manifest с SBOM/CVE pre/post summary. В production попадает ровно этот digest. Изменение тега образа после проверки не влияет на deploy.

## Server worker

- Запускается systemd timer/service под отдельным непривилегированным deploy-user, с одной блокировкой на проект. Он читает только локальный state directory с правами `0700`; не требует SSH agent, docker socket в контейнере или записи в исходный git checkout.
- При `git_tag` проверяет origin, exact tag target, cryptographic signature по allowlisted public key и соответствие signed manifest. При `queue_file` проверяет аутентичность/целостность доставки и идемпотентность candidate id. Непроверенный, повторный или устаревший кандидат отклоняется и не меняет production.
- До изменения сервиса проверяет, что digest доступен, manifest валиден, текущая версия записана как rollback target, а production config не менялась инструментом. Production `.env`, firewall, SSH, TLS и пользовательские данные не редактируются.
- Развёртывание выполняется через заранее определённый per-project adapter с timeout. После старта обязательны readiness/health check и минимальный smoke test. При неуспехе, timeout или failed health check worker автоматически возвращает сохранённый previous digest, повторяет health check и создаёт alert с outcome rollback.
- Database migrations не запускаются автоматически вместе с dependency deploy. Они разрешены лишь отдельным одобренным adapter'ом с backup, проверенной обратимостью и documented rollback plan.
- Статус жизненного цикла (`pending`, `running`, `healthy`, `failed`, `rolled_back`) и SHA/digests сохраняются локально и отправляются через notifier без секретов/полных логов.

## Definition Of Done

- [x] E2E-тест разворачивает конкретный digest, а изменение mutable registry tag не меняет применяемый артефакт.
- [x] Поддельный/неподписанный tag, неверный SHA, digest или повторный candidate отклоняются до изменения сервиса.
- [x] Тест health-check failure автоматически откатывает previous digest и сообщает `rolled_back`; успешный rollout сообщает `healthy`.
- [x] Проверены project lock, restart worker, идемпотентность и сохранение статуса после сбоя питания/процесса.
- [x] Тест подтверждает, что worker не меняет production `.env`, TLS/firewall/SSH и не запускает неразрешённые database migrations.
- [x] README и `docs/runbook-prod.md` описывают ключи подписи, добавление проекта, health/smoke checks, ручной rollback и recovery из состояния `failed`.

## Related

- Part D (candidate, transport, notifications): `docs/backlog/todo/13-07-26-app-init-d-deploy-notify.md`
- Part E (критерий приёмки #12): `docs/backlog/todo/13-07-26-app-init-e-acceptance.md`
- Part H (mock production target для E2E-теста deploy): `docs/backlog/todo/13-07-26-app-init-h-test-fixtures.md`
- Part I (локальный bootstrap, ключи подписи, runbook): `docs/backlog/todo/13-07-26-app-init-i-local-bootstrap.md`
- Production runbook: `docs/runbook-prod.md`

[Short summary](../short/13-07-26-app-init-g-production-deploy.md)
