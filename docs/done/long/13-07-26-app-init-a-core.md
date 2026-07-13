---
type: task
status: done
project: app
created: 2026-07-13
area:
  - core
  - architecture
---

**Commits:**
- app — no commit yet: `app/` was scaffolded without `git init` at the user's request (they will initialize and link the repo later). All files below exist on disk, uncommitted.

# ТЗ: vuelta — часть A. Стек, архитектура, конфигурация

Часть общего ТЗ на `vuelta` (см. [[Related]]). Эта часть фиксирует фундамент: язык реализации, структуру модулей, схему конфига и таблицу поддерживаемых стеков/апдейтеров. Остальные части (пайплайн, безопасность, деплой/CLI, приёмка) на неё опираются.

## 3. Технологический стек

**Язык реализации: Go.**

Обоснование:
- Один статический бинарник без рантайма — просто разложить по разным машинам (ноутбук, сервер) без установки зависимостей.
- Быстрая компиляция, простая кросс-компиляция под macOS/Linux (`GOOS=darwin`, `GOOS=linux`).
- Зрелые библиотеки для работы с git (`go-git` или обёртка над системным `git`), YAML (`gopkg.in/yaml.v3`), exec/subprocess — всё что нужно есть в стандартной библиотеке или стабильных пакетах.
- Хорошо подходит для CLI-тулз такого рода (аналог `gh`, `docker`, `trivy` — тоже написаны на Go).

Если исполнитель (Claude Code) сочтёт нужным — допустима реализация на Rust с эквивалентной функциональностью (`clap` для CLI, `serde_yaml` для конфига, `git2`/системный `git` через `std::process::Command`). Выбор фиксируется в начале работы и не меняется по ходу реализации.

**Внешние зависимости времени выполнения** (не встраиваются в бинарник, должны быть установлены в окружении):
- `git`
- `docker` / `docker compose`
- `trivy` и/или `osv-scanner` (опционально, для CVE-скана)
- Пакетные менеджеры по стекам проекта (`poetry`/`uv`/`pip-tools`, `npm`/`pnpm`) — вызываются **только внутри Docker-контейнеров** (см. раздел 6). На хосте они не устанавливаются и не запускаются: install-скрипты пакетов (postinstall и т.п.) исполняют произвольный код и должны быть изолированы от хоста. На хосте в результате апдейта меняются только файлы фиксации версий.

## 4. Архитектура

```
vuelta/
├── cmd/
│   └── vuelta/          # main.go, точка входа CLI
├── internal/
│   ├── config/              # чтение и валидация config.yaml
│   ├── scanner/              # валидация только явно заданных project paths, определение стека
│   ├── updater/               # апдейт версий по стекам (python/js/docker)
│   ├── vulnscan/               # интеграция trivy/osv-scanner
│   ├── githubalerts/            # read-only GitHub Dependabot/Security Advisories API
│   ├── sandbox/                 # одноразовая безопасная рабочая копия для update/test
│   ├── testrunner/              # запуск docker compose test
│   ├── autofix/                  # опциональный вызов claude -p при падении тестов
│   ├── gitops/                    # commit, push, теги
│   ├── tasks/                      # создание/чтение задачи на деплой
│   └── notify/                      # webhook/telegram уведомления
├── config.example.yaml
└── README.md
```

Инструмент — **однократно исполняемый CLI**, без резидентного демона. Периодичность обеспечивается внешним планировщиком (launchd/systemd timer), который просто запускает `vuelta run` по расписанию.

## 5. Конфигурация

Файл `~/.config/vuelta/config.yaml`:

```yaml
notify:
  webhook_url: "https://hooks.example.com/vuelta"   # опционально
  telegram:
    bot_token: ""
    chat_id: ""

vuln_scan:
  enabled: true
  tool: trivy            # trivy | osv-scanner
  fail_on_severity: HIGH  # CRITICAL | HIGH | MEDIUM
  database_max_age_hours: 24  # устаревшая/недоступная база — ошибка security-gate, не "чистый" результат
  image_scan:
    enabled: true
    tool: trivy          # trivy — обязательный portable scanner; docker_scout — дополнительный enrichment
    platforms: ["linux/amd64"]
    vex: auto            # применить проверенные VEX attestations, если их публикует registry/DHI

github_advisories:
  enabled: true
  api_url: "https://api.github.com"  # совместимо с GitHub Enterprise через иной URL
  token_env: "GITHUB_TOKEN"          # необязателен для public repo; токен read-only, не передаётся в контейнеры
  required_for_github_remotes: false  # true: API error/нет доступа блокирует commit для GitHub remote

update:
  min_release_age_days: 7  # не брать версии моложе N дней — защита от свежезалитых вредоносных релизов (см. раздел 6)
  images:                  # каждый образ — неизменяемый digest из доверенного registry; без latest/lts-тегов
    python-poetry: "python:3.12-slim@sha256:<digest>"
    python-uv: "ghcr.io/astral-sh/uv@sha256:<digest>"
    python-pip-tools: "python:3.12-slim@sha256:<digest>"
    node: "node:22@sha256:<digest>"
  tools:                   # точные версии инструментов внутри подготовленных образов
    npm_check_updates: "17.1.16"
    poetry: "<exact-version>"
    pip_tools: "<exact-version>"

autofix:
  enabled: false          # если true — при падении тестов вызывается claude -p
  claude_bin: "claude"
  max_turns: 10
  allowed_tools: "Read,Edit,Grep"  # без Bash: лог теста/дифф — недоверенный ввод, см. часть C

deploy_task:
  mode: git_tag           # git_tag | queue_file
  tag_prefix: "deploy-pending"   # для git_tag: deploy-pending/<project>
  queue_file: "~/.config/vuelta/tasks.jsonl"  # для queue_file

workspaces:
  - path: ~/projects/api-service
    stack: python
    package_manager: poetry        # poetry | uv | pip-tools
    test:
      compose_file: docker-compose.test.yml
      service: test
      run_args: ["--rm"]
    branch: main
    remote: origin

  - path: ~/projects/frontend-app
    stack: node
    package_manager: pnpm          # npm | pnpm
    test:
      compose_file: docker-compose.test.yml
      service: test
      run_args: ["--rm"]
    branch: main
    remote: origin

  - path: ~/projects/worker-service
    stack: docker
    test:
      compose_file: docker-compose.test.yml
      service: test
      run_args: ["--rm"]
    branch: main
    remote: origin
    docker_images:                 # только эти project-relative files анализируются/обновляются
      files: ["Dockerfile", "compose.production.yml"]
      platforms: ["linux/amd64"]

git:
  push_mode: review_branch         # review_branch (по умолчанию) | direct_branch
  allowed_changed_paths:           # обязательный allowlist, иначе откат и ручной review
    - "poetry.lock"
    - "pyproject.toml"
    - "uv.lock"
    - "requirements.in"
    - "requirements.txt"
    - "package.json"
    - "package-lock.json"
    - "pnpm-lock.yaml"
    - "Dockerfile*"
```

Валидация конфига — при запуске: проверка существования каждого `workspaces[].path`, наличия в нём git-репозитория, корректности `stack`/`package_manager`, неизменяемых digest образов и allowlist путей. **Scanner никогда не обходит родительские каталоги и не обнаруживает новые проекты автоматически:** run/scan обрабатывают только пути из `workspaces`. `docker_images.files` — только project-relative regular files без `..`/symlink. `test` — структурированный allowlisted профиль, а не произвольная shell-команда. Дополнительно проверяются права файла конфига: если не `0600` — предупреждение.

## 6. Поддерживаемые стеки и стратегия апдейта

| Stack | Package manager | Команда апдейта | Файл(ы) фиксации версий |
|---|---|---|---|
| `python` | `poetry` | `poetry update` | `poetry.lock` |
| `python` | `uv` | `uv lock --upgrade` | `uv.lock` |
| `python` | `pip-tools` | `pip-compile --upgrade requirements.in` | `requirements.txt` |
| `node` | `npm` | `npx npm-check-updates@17.1.16 -u && npm install` (точная версия ncu) | `package-lock.json` |
| `node` | `pnpm` | `pnpm up --latest` | `pnpm-lock.yaml` |
| `docker` | — | парсинг `FROM` и явно перечисленных `image:` в project-local Dockerfile/Compose-файлах; запрос digest для того же version tag через `docker manifest` или `crane`, замена только digest | перечисленные Dockerfile/Compose-файлы (tag+digest пинятся явно) |

Модуль `updater` — интерфейс `Updater` с методом `Update(projectPath string) (changed bool, err error)`, отдельная реализация на каждый стек. Для `docker`-стека допускается комбинирование с python/node в одном проекте (если есть и Dockerfile, и requirements/package.json — апдейтятся оба).

**Запуск апдейта — только в контейнере.** Он работает не с исходным репозиторием, а с одноразовой очищенной рабочей копией без `.git`, `.env`, секретов и untracked-файлов. На хост возвращаются только файлы, прошедшие `git diff --check` и `git.allowed_changed_paths`; подробная модель изоляции — часть F. Образы и инструменты закреплены точными digest/версиями. На хосте пакетные менеджеры не запускаются никогда. Исключение — `docker`-стек: `docker manifest inspect`/`crane` читают только метаданные registry и не исполняют чужой код, их допустимо вызывать с хоста.

Allowlist — это не только имя файла: `package.json` допускает изменения исключительно в полях зависимостей, `pyproject.toml`/`requirements.in` — только dependency constraints, `Dockerfile` — только digest после `FROM`; scripts, registry URL, hooks, CI и compose-файлы менять запрещено. Lock-файлы валидируются штатным package manager в sandbox.

**Минимальный возраст версии.** Апдейтер не принимает версии моложе `update.min_release_age_days` (по умолчанию 7 дней): свежезалитая вредоносная версия пакета (сценарии event-stream, ua-parser-js, xz) не детектится CVE-сканером. Cooldown дополняет закреплённые образы, изолированный runner и CVE-гейт; он не является достаточной защитой сам по себе. Где есть нативная поддержка — использовать её (`pnpm` `minimumReleaseAge`, `npm-check-updates --cooldown`); для остальных менеджеров vuelta после апдейта парсит дифф lock-файла, проверяет даты публикации новых версий через registry API (npm/PyPI) и откатывает слишком свежие.

**Docker images.** Для каждого разрешённого image reference сохраняется version tag и обновляется только digest того же тега: «поднять major» — отдельное ручное изменение, а не действие updater. После смены digest vuelta сканирует base image по digest; для deployable-проекта собирает и сканирует финальный runtime image по platform из профиля, затем передаёт именно этот digest в deploy candidate. Неподписанные/неразрешённые registry, `latest` и image без digest блокируют run. Docker Hardened Images поддерживаются, но не обязательны: их VEX attestation можно учитывать только как проверенное исключение, не как безусловное игнорирование CVE.

## Related

- Part B (пайплайн): `docs/backlog/todo/13-07-26-app-init-b-pipeline.md`
- Part C (безопасность): `docs/backlog/todo/13-07-26-app-init-c-safety.md`
- Part D (деплой/CLI/логи): `docs/backlog/todo/13-07-26-app-init-d-deploy-notify.md`
- Part E (цель/приёмка): `docs/backlog/todo/13-07-26-app-init-e-acceptance.md`
- Part F (изоляция runner): `docs/backlog/todo/13-07-26-app-init-f-runner-isolation.md`
- Part G (production deploy worker): `docs/backlog/todo/13-07-26-app-init-g-production-deploy.md`
- Part H (fixtures и моки для локальной проверки): `docs/backlog/todo/13-07-26-app-init-h-test-fixtures.md`
- Part I (локальный bootstrap, сборка, runbook): `docs/backlog/todo/13-07-26-app-init-i-local-bootstrap.md`

[Short summary](../short/13-07-26-app-init-a-core.md)
