**Commits:**
- app — no Git commit: `app/` is not a Git repository; at the user's direction its changes remain on disk uncommitted.

---
type: task
status: done
project: app
created: 2026-07-13
area:
  - testing
  - fixtures
  - acceptance
related_docs:
  - docs/backlog/todo/13-07-26-app-init-b-pipeline.md
  - docs/backlog/todo/13-07-26-app-init-c-safety.md
  - docs/backlog/todo/13-07-26-app-init-e-acceptance.md
  - docs/backlog/todo/13-07-26-app-init-f-runner-isolation.md
  - docs/backlog/todo/13-07-26-app-init-g-production-deploy.md
---

# ТЗ: vuelta — часть H. Fixtures и моки для локальной проверки

Часть общего ТЗ на `vuelta` (см. [[Related]]). Части A–G описывают инструмент, но критерии приёмки E #1–#14 требуют набор фиктивных проектов, вредоносных сценариев и внешних моков, которые нигде не заданы как deliverable. Эта часть закрывает пробел: без fixtures ни один сценарий приёмки локально не прогоняется.

Все fixtures — маленькие, детерминированные, версии зависимостей и digest'ы закреплены. Они лежат внутри `app/` (например, `app/testdata/fixtures/`) и используются интеграционными тестами и ручной локальной проверкой (`vuelta run` против временной копии fixture).

## Fixture-проекты

Каждый — самостоятельный git-репозиторий (инициализируется в setup теста, а не хранится вложенным `.git`) с `docker-compose.test.yml`, проходящим policy части F.

1. **`py-poetry-ok`** — `python` + `poetry`. Валидный `poetry.lock`, зелёный тест. Есть устаревшая, но безопасная зависимость, у которой существует более новый релиз старше `min_release_age_days`. Базовый happy-path для критерия #1.
2. **`node-pnpm-ok`** — `node` + `pnpm`. Валидный `pnpm-lock.yaml`, зелёный тест. Аналогично покрывает второй стек критерия #1.
3. **`docker-app-ok`** — `docker`-стек (deployable). `Dockerfile` с `FROM ...@sha256:<digest>` и `compose.production.yml` с явным `image:@sha256:<digest>`. Апдейтится только digest того же тега; собирается и сканируется финальный runtime image (критерии #1, #14, вход для G).
4. **`py-poetry-failtest`** — как #1, но после апдейта тест намеренно красный. Для критерия #2 (без автофикса) и #8 (с автофиксом).
5. **`node-pnpm-cve`** — апдейт подтягивает пакет с известной CVE ≥ `fail_on_severity` (зафиксированная версия из тестовой БД сканера). Для критерия #3 и разницы pre/post из части C.
6. **`docker-app-cve`** — обновлённый base image digest вносит high/critical CVE в OS-пакет. Для критерия #14.

## Вредоносные / политикой запрещённые fixtures (часть F, критерий #11)

- **`malicious-postinstall`** — пакет с install/postinstall-скриптом, который пытается прочитать `~/.ssh`, `.env`, `.git`, обратиться к Docker socket и записать файл вне allowlist. Тест доказывает, что из sandbox ничего из этого не видно и рабочее дерево не меняется.
- **`bad-compose-*`** — набор `docker-compose.test.yml`, каждый с одним запрещённым полем: `privileged`, `network_mode: host`, `pid: host`, `ipc: host`, монтирование docker socket, абсолютный host mount, `env_file`, `devices`, mutable image tag. Каждый должен быть отклонён policy-проверкой до запуска.
- **`escape-symlink`** — проект с symlink и `..`-путём, ведущими за пределы project path, и с попыткой изменить файл вне `git.allowed_changed_paths`. Для критериев #11 и #13.

## Внешние моки

- **`mock-claude`** — исполняемый скрипт вместо `claude_bin`: детерминированно «чинит» тест в `py-poetry-failtest` (успешный автофикс) и во втором режиме оставляет тест красным (провальный автофикс с полным откатом, включая созданные им untracked-файлы). Критерий #8.
- **`mock-github-alerts`** — локальный HTTP-стаб GitHub API: отдаёт paginated `dependabot/alerts` и Global Security Advisories, поддерживает public (без токена) и private (fine-grained `Dependabot alerts: read`) режимы. Тест проверяет сопоставление alert'ов и что токен не попадает в Docker/лог/уведомление. Критерий #10.
- **`mock-registry`** — локальный OCI-registry (или стаб `docker manifest`/`crane`) с закреплёнными digest'ами и tag→digest маппингом, включая сценарий «mutable tag сменился, а применяется прежний digest». Критерии #12, #14 и egress-allowlist части F/I.
- **`mock-deploy-target`** — локальный stand-in production worker'а из части G: принимает signed tag / queue-запись, эмулирует readiness/health/smoke check с управляемым исходом (healthy и failing→rolled_back), отклоняет поддельный tag/SHA/digest и повторный candidate. Критерий #12.

## Definition Of Done

- [x] Fixtures #1–#6 реализованы, воспроизводимы одной setup-функцией и используются интеграционными тестами частей B/C/F.
- [x] Вредоносные/запрещённые fixtures доказывают fail-closed поведение sandbox и compose-policy (критерии #11, #13).
- [x] Моки `claude`, GitHub alerts, registry и deploy-target подключаются через конфиг (`claude_bin`, `api_url`, registry endpoint, deploy transport) без правки кода.
- [x] Ни один digest/версия в fixtures не плавает: всё закреплено, тесты детерминированы и не ходят в реальную сеть.
- [x] README и `docs/runbook-local.md` (часть I) описывают, как прогнать приёмку #1–#14 на этих fixtures локально.

## Related

- Part B (пайплайн, который прогоняется на fixtures): `docs/backlog/todo/13-07-26-app-init-b-pipeline.md`
- Part C (CVE-скан, автофикс, GitHub alerts): `docs/backlog/todo/13-07-26-app-init-c-safety.md`
- Part E (критерии приёмки #1–#3, #8, #10–#14): `docs/backlog/todo/13-07-26-app-init-e-acceptance.md`
- Part F (sandbox и compose-policy, которые проверяют fixtures): `docs/backlog/todo/13-07-26-app-init-f-runner-isolation.md`
- Part G (production worker, эмулируемый `mock-deploy-target`): `docs/backlog/todo/13-07-26-app-init-g-production-deploy.md`
- Part I (локальный bootstrap и runbook): `docs/backlog/todo/13-07-26-app-init-i-local-bootstrap.md`

[Short summary](../short/13-07-26-app-init-h-test-fixtures.md)
