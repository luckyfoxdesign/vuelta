---
type: task
status: done
project: app
created: 2026-07-13
area:
  - pipeline
---

**Commits:**
- app — no commit yet: `app/` still has no `git init` (deferred at the user's request, same as part A). All files below exist on disk, uncommitted.

# ТЗ: vuelta — часть B. Основной пайплайн апдейта

Часть общего ТЗ на `vuelta` (см. [[Related]]). Описывает последовательность шагов `vuelta run` для каждого воркспейса и требования к прогону тестов в Docker. Опирается на `Updater`/config из части A. Шаги 4 и 6 (CVE-скан, автофикс) детализированы в части C — здесь они присутствуют как точки пайплайна.

## 7. Основной пайплайн (`vuelta run`)

Для каждого воркспейса — последовательно и под process-lock, чтобы таймеры не пересекались. Все изменяющие действия происходят только в одноразовой копии; исходное дерево пользователя не меняется и не требует рискованного `git restore`.

1. **Preflight.** Взять только очередной явно заданный `workspaces[].path`; никаких parent-directory scan/discovery нет. Проверить чистоту исходного репозитория, canonical path/remote, конфиг и доступность обязательных инструментов. Грязный репозиторий пропускается. Выполнить `git fetch --prune`, зафиксировать точный base SHA удалённой целевой ветки и создать одноразовую копию только tracked-файлов, без `.git`, `.env`, секретов и untracked-файлов (часть F).
2. **Security baseline.** До апдейта получить GitHub Dependabot alerts для GitHub remote и запустить локальный CVE-скан. Для Docker-проекта baseline включает каждый текущий разрешённый base image по digest и последний production runtime digest, если он есть. Ошибка обязательного источника, недоступная/слишком старая база или неразобранный ответ — security failure, а не «уязвимостей нет». Baseline сохраняется как структурированный отчёт без секретов.
3. **Апдейт версий.** Вызвать соответствующий `Updater` внутри изолированного контейнера. Применить минимальный возраст версий. Docker updater меняет digest только у разрешённых `FROM`/`image:` reference в перечисленных project-local files. Если изменений нет — сообщить об уже открытых уязвимостях baseline (если есть) и перейти к следующему проекту.
4. **Проверка изменения.** Допускаются только пути из `git.allowed_changed_paths` и только их dependency-структуры: версия в manifest, lock data или `FROM` digest. Изменения script/registry/hook/CI/compose полей, symlink/submodule/hook-изменения запрещены; `git diff --check` проходит. Нарушение — удалить одноразовую копию, уведомить и пропустить проект.
5. **Security post-check.** Повторить Trivy/OSV и GitHub alerts. Для Docker-проекта сканировать каждый обновлённый base image по exact digest; для deployable проекта после build сканировать финальный runtime image по exact digest и target platform. Апдейт блокируется, если добавил уязвимость уровня ≥ порога, не уменьшил обязательный remediation-target либо сканер/API завершился ошибкой. Известные старые CVE не должны мешать безопасному частичному улучшению: в отчёт попадает pre/post-разница и отдельная задача remediation. Правила исключений, образов и advisory-источников — часть C.
6. **Тесты в Docker.** Выполнить структурированный профиль `test` в sandbox. Таймаут настраиваемый, по умолчанию 15 минут. Тестовый compose-файл проходит policy-проверку: без host network/PID, privileged, docker socket, абсолютных host mounts, `env_file`/автоподхвата `.env` и mutable образов.
   - **Успех** → шаг 8.
   - **Провал без автофикса** → удалить одноразовую копию, залогировать безопасное summary, уведомить, следующий проект.
   - **Провал с автофиксом** → шаг 7.
7. **Автофикс (опционально).** `claude -p` запускается только внутри той же изолированной копии и с `Read,Edit,Grep`, без `Bash`; повторить тест ровно один раз. При успехе всегда push в `vuelta/autofix/<project>-<YYYY-MM-DD>` для ревью, deploy-кандидат не создавать. При повторном провале удалить копию и уведомить.
8. **Commit.** Создать commit `chore(deps): update dependencies YYYY-MM-DD`; тело содержит только allowlisted package/version summary и ссылки/идентификаторы CVE, без сырых логов и диффов. Перед commit повторно убедиться, что base SHA не изменился.
9. **Push и handoff.** По умолчанию push в `vuelta/deps/<project>-<YYYY-MM-DD>` для review/защищённого merge. `direct_branch` — явно включаемое исключение: допускается только при защищённой ветке и успешной проверке fast-forward. Deploy-кандидат создаётся только для уже одобренного commit SHA; он содержит SHA и immutable artifact digest (части D, G).
10. **Уведомление и очистка.** Отправить результат по проекту и надёжно удалить одноразовую копию. `--dry-run` проходит шаги 1–7, но не создаёт commit/push/deploy-кандидат и всегда удаляет копию.

По завершении обхода всех воркспейсов — итоговое summary-уведомление (сколько обновлено, сколько пропущено, сколько провалилось).

## 8. Тесты в Docker

Каждый проект задаёт `docker-compose.test.yml` (или эквивалент), который запускается только в sandbox. Профиль `test` — не произвольная shell-строка: он выбирает allowlisted compose/service/arguments, которые валидируются перед исполнением. Тесты исполняют код только что обновлённых зависимостей, поэтому политика контейнера из части F обязательна и проверяется автоматически.

## Related

- Part A (стек/архитектура/конфиг): `docs/backlog/todo/13-07-26-app-init-a-core.md`
- Part C (безопасность, детали шагов 4 и 6): `docs/backlog/todo/13-07-26-app-init-c-safety.md`
- Part D (деплой-задача, шаг 9): `docs/backlog/todo/13-07-26-app-init-d-deploy-notify.md`
- Part E (цель/приёмка, критерии #1, #2, #3): `docs/backlog/todo/13-07-26-app-init-e-acceptance.md`
- Part F (изоляция runner): `docs/backlog/todo/13-07-26-app-init-f-runner-isolation.md`
- Part G (production deploy worker): `docs/backlog/todo/13-07-26-app-init-g-production-deploy.md`

[Short summary](../short/13-07-26-app-init-b-pipeline.md)
