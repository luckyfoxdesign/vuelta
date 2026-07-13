**Commits:**
- app — no Git commit (the app directory is intentionally not a Git repository)

---
type: task
status: done
project: app
created: 2026-07-13
area:
  - security
  - sandbox
  - supply-chain
related_docs:
  - docs/backlog/todo/13-07-26-app-init-a-core.md
  - docs/backlog/todo/13-07-26-app-init-b-pipeline.md
  - docs/backlog/todo/13-07-26-app-init-c-safety.md
---

# ТЗ: vuelta — часть F. Изолированный runner обновления и тестов

## Goal

Исполнять код package manager, install scripts, тестов и опционального автофикса так, чтобы он не получал доступ к исходному рабочему дереву, `.git`, локальным секретам, Docker socket или другим данным хоста. На хост возвращается только проверенный набор dependency-изменений.

## Модель выполнения

1. Runner берёт только `workspaces[].path` из конфигурации — не обходит parent directories, не ищет другие git-репозитории и не принимает путь из CLI вне этого списка. После preflight создать новый временный каталог с правами `0700` и извлечь в него только tracked-файлы exact base SHA (`git archive` или эквивалент). Не копировать `.git`, ignored/untracked-файлы, `.env*`, ключи, credentials, сокеты и файлы за пределами репозитория. Canonical path каждого проекта проверяется до создания копии; символическая ссылка не может вывести за пределы явно заданного project path.
2. Контейнер updater получает writable mount только этого временного каталога. Он работает non-root, с `--security-opt no-new-privileges`, `--cap-drop ALL`, без `privileged`, host network/PID/IPC, Docker socket и host bind mounts; задаются CPU, memory, PIDs и timeout. Образ и все его инструменты фиксируются exact digest/версией.
3. Нужная для package manager сеть разрешена только в отдельной update-фазе через egress-policy/proxy с allowlist package registries. Docker-аргументы сами по себе не обеспечивают доменный allowlist: если policy не может быть применена, update не стартует. Никакие host env и GitHub token в контейнер не передаются.
4. Перед тестом sandbox пересоздаётся из результата обновления. Тестовые образы должны быть уже закреплены digest и доступны локально; тестовая фаза не имеет внешней сети по умолчанию. Допускается только явно объявленная isolated test network между сервисами.
5. Перед переносом результата в git working copy сравнить sandbox с base SHA. Разрешены только paths из `git.allowed_changed_paths`, regular files и ожидаемые mode changes; запрещены `.git*`, hooks, submodules, symlinks, device files и любой путь вне allowlist. Затем выполнить `git diff --check`. При провале временный каталог удаляется, исходное дерево не меняется.

## Политика `docker-compose.test.yml`

До запуска runner разбирает compose-конфигурацию и отвергает: `privileged`, `network_mode: host`, `pid: host`, `ipc: host`, Docker socket, абсолютные host-path mounts, `env_file`, неявный `.env`, `devices`, небезопасные capabilities и mutable image tags. Профиль `test` не передаётся в shell как произвольный текст: конфиг задаёт allowlisted compose-файл, service и аргументы.

Если тесту необходимы fixtures/credentials, они передаются как специально созданные тестовые значения внутри sandbox, никогда не из host `.env` или production secret store.

## Автофикс

`claude -p` получает только редактированный тестовый summary и allowlisted diff, запускается в sandbox без `Bash` и не может пережить завершение run. Даже успешный автофикс проходит тот же diff-policy и уходит только в review-ветку.

## Definition Of Done

- [x] Интеграционный тест доказывает, что sandbox содержит только tracked-файлы base SHA и не содержит `.env`, `.git` и untracked files; извлечение отклоняет symlinked project path.
- [x] Тесты подтверждают rejection запрещённых compose-полей, mutable image tag и попыток изменить файл вне allowlist.
- [x] Cleanup sandbox остаётся deferred для update error, test failure, timeout и `--dry-run`; пользовательское дерево изменяется только через landing copy.
- [x] Тесты проверяют non-root/cap-drop/no-new-privileges/resource limits и fail-closed при недоступной egress-policy.
- [x] README содержит требования к test compose, registry allowlist и процедуру добавления нового проекта.

## Related

- Part A: `docs/backlog/todo/13-07-26-app-init-a-core.md`
- Part B: `docs/backlog/todo/13-07-26-app-init-b-pipeline.md`
- Part C: `docs/backlog/todo/13-07-26-app-init-c-safety.md`
- Part D (deploy-кандидат из проверенного результата sandbox): `docs/backlog/todo/13-07-26-app-init-d-deploy-notify.md`
- Part E (критерии приёмки #11, #13): `docs/backlog/todo/13-07-26-app-init-e-acceptance.md`
- Part G (production deploy проверенного артефакта): `docs/backlog/todo/13-07-26-app-init-g-production-deploy.md`
- Part H (fixtures: malicious install script, запрещённый test compose): `docs/backlog/todo/13-07-26-app-init-h-test-fixtures.md`
- Part I (локальная egress-policy и bootstrap): `docs/backlog/todo/13-07-26-app-init-i-local-bootstrap.md`

[Short summary](../short/13-07-26-app-init-f-runner-isolation.md)
