---
type: task
status: done
project: app
created: 2026-07-13
area:
  - security
---

**Commits:**
- app — no commit yet: `app/` has no Git repository at the user's request. All code files below remain on disk, uncommitted.

# ТЗ: vuelta — часть C. Автофикс, CVE-скан и безопасность

Часть общего ТЗ на `vuelta` (см. [[Related]]). Собирает все требования безопасности и рискованные опциональные фичи (автофикс через `claude -p`, CVE-скан) в одном месте. Эти шаги вызываются из пайплайна части B (шаги 4 и 6) и конфигурируются блоками `vuln_scan`/`autofix` из части A.

## Автофикс (пайплайн, шаг 6)

Вызов `claude -p` с редактированным summary падения теста и diff allowlisted-файлов, ограниченный набор инструментов (`--allowedTools`, `--max-turns` из конфига), выполняется только в sandbox-контейнере. После завершения — повторный прогон профиля `test` **один раз**. Если снова красный — sandbox удаляется, логируется статус, отправляется уведомление.

Никаких повторных попыток автофикса — избегаем циклов и неконтролируемых расходов. По умолчанию `autofix.enabled: false`.

Обязательные ограничения:

- **`allowedTools` по умолчанию — `Read,Edit,Grep`, без `Bash`.** Лог упавшего теста и diff — недоверенный ввод: их содержимое контролирует только что обновлённый сторонний пакет, и через текст ошибки возможен prompt injection в автономного агента. Ограничение инструментов не является sandbox само по себе, поэтому агент получает только одноразовую копию проекта и не имеет mount'ов секретов, `.git` или хоста. `Bash` в MVP запрещён.
- **Результат автофикса не попадает в основную ветку без ревью.** Успешный автофикс коммитится и пушится в отдельную ветку `vuelta/autofix/<project>-<YYYY-MM-DD>` с уведомлением «требуется ревью»; deploy-задача не создаётся. Автоматический push в основную ветку разрешён только для чистых lock-file апдейтов без вмешательства ИИ.

## CVE-скан (пайплайн, шаг 4)

Security-gate состоит из baseline **до** апдейта и post-check **после** него. `trivy fs` или `osv-scanner` анализирует lock-файлы; для production-образа отдельно сканируется собранный immutable digest. Ошибка, пустой/непарсируемый результат или база старше `database_max_age_hours` — fail closed для проекта.

### Docker image CVE scan

Скан lock-файлов не покрывает ОС-пакеты в базовом образе и финальные слои runtime image. Поэтому для каждого Docker-проекта обязательны две проверки: обновлённый `FROM`/внешний `image:` по exact digest и собранный production runtime image по exact digest+platform. Базовая реализация — `trivy image --scanners vuln` с JSON-результатом; она выявляет OS packages и application dependencies. Сканирование по tag, а не digest, запрещено.

Для Docker Hardened Images и registry, публикующих VEX attestations, Trivy запускается с VEX repository mode для того же digest. VEX может исключить только documented non-exploitable finding; scanner сохраняет идентификатор VEX и число подавленных finding в audit summary. `--ignore-unfixed`, blanket ignore и локальный неотслеживаемый VEX-файл запрещены. Docker Scout допускается как optional enrichment для SBOM/provenance/VEX и remediation links, но не заменяет Trivy gate и не становится обязательной внешней подпиской.

Решение основано на разнице pre/post, а не на «в репозитории не должно быть ни одной старой CVE»: блокировать добавленную или ухудшенную уязвимость уровня ≥ `fail_on_severity`; успешное уменьшение уже существующего риска разрешать и фиксировать как remediation. Для каждого оставшегося high/critical finding отчёт содержит идентификатор, затронутую версию, наличие fixed version и источник. Исключение разрешается только через tracked policy-файл: причина, владелец, дата истечения; просроченное исключение блокирует run. Нельзя скрывать finding флагом командной строки.

### GitHub Dependabot alerts и Security Advisories API

Для remote на GitHub модуль `githubalerts` вызывает read-only `GET /repos/{owner}/{repo}/dependabot/alerts`, обрабатывает pagination и сопоставляет open alert с manifest/пакетом после апдейта. По GHSA/CVE identifier он дополнительно обогащает finding через read-only Global Security Advisories API, чтобы получить диапазон уязвимых и patched версий. Public repo допускает запрос без токена. Для private repo требуется fine-grained token только с `Dependabot alerts: read`; его имя задаётся `token_env`, значение не передаётся в Docker и не логируется. Никакие endpoint'ы изменения/закрытия alert не вызываются.

`required_for_github_remotes: true` делает недоступность API, 401/403, rate limit или неизвестный remote security failure. При `false` локальный Trivy/OSV остаётся обязательным источником, а предупреждение GitHub alerts явно отображается в результате. GitHub alert — дополнительный источник и не заменяет локальный скан: у него иной момент обновления и покрытие.

CVE-скан ловит только **известные** уязвимости. Cooldown `update.min_release_age_days`, закреплённые образы/инструменты и изолированный runner снижают риск свежей компрометации, но не дают абсолютной гарантии.

## 15. Безопасность

- Никогда не коммитить и не логировать содержимое `.env`/секретов — при формировании diff'а для сообщения коммита/уведомления явно исключать файлы из `.gitignore` и любые пути, похожие на секреты (`.env`, `*.pem`, `*secret*`).
- `claude -p` в автофиксе запускается с ограниченным `--allowedTools` (без сетевых операций, без доступа к файлам вне директории проекта) и с `--max-turns`, чтобы исключить неконтролируемые правки и расходы.
- Webhook/Telegram токены — только через конфиг-файл с правами `0600`, не через аргументы командной строки (чтобы не светились в `ps aux`).
- Установка и обновление зависимостей — **только внутри Docker-контейнеров** (часть A, раздел 6): install-скрипты пакетов исполняют произвольный код. Контейнер апдейта получает только директорию проекта — без переменных окружения хоста, без docker socket, без `~/.ssh`. На хосте пакетные менеджеры не запускаются; локально меняются только файлы фиксации версий.
- Контейнер не монтирует исходный проект: он получает очищенную одноразовую копию без `.git`, ignored/untracked-файлов и секретов. Он запускается non-root, с `no-new-privileges`, без Linux capabilities, без docker socket/host network/host PID и с лимитами CPU/RAM/PIDs. Сеть разрешается только на фазе скачивания пакетов и только к allowlisted registry; во время тестов по умолчанию отключена, кроме явно описанных тестовых сервисов. Подробная исполнимая политика — часть F.
- Docker image updater и scanner читают только project-relative `docker_images.files` в текущем явно заданном проекте. Они не обходят соседние каталоги, не следуют symlink и не анализируют Dockerfile/Compose-файлы, не перечисленные в конфиге.
- Любой diff вне allowlist dependency-файлов, изменение недопустимого поля manifest, symlink/submodule/hook или нефиксированный digest образа — security failure. Автоматический commit не включает произвольные изменения, даже если тесты зелёные.
- Production получает ровно проверенный immutable image digest и проверяет подпись/разрешённый origin deploy-кандидата; `git pull` с повторной сборкой на сервере не является допустимой заменой (часть G).
- В webhook/Telegram уходит только краткое summary без логов тестов и диффов — в вывод тестов регулярно попадают переменные окружения и строки подключения. Полный лог — только в локальный файл с правами `0600` (часть D, раздел 14).
- `webhook_url` при логировании (в т.ч. ошибок доставки) редактируется — в URL часто встроен токен.

## Related

- Part A (конфиг `vuln_scan`/`autofix`): `docs/backlog/todo/13-07-26-app-init-a-core.md`
- Part B (место в пайплайне): `docs/backlog/todo/13-07-26-app-init-b-pipeline.md`
- Part E (критерии приёмки #2, #3 проверяют именно эти сценарии): `docs/backlog/todo/13-07-26-app-init-e-acceptance.md`
- Part F (изоляция runner): `docs/backlog/todo/13-07-26-app-init-f-runner-isolation.md`
- Part G (production deploy worker): `docs/backlog/todo/13-07-26-app-init-g-production-deploy.md`

[Short summary](../short/13-07-26-app-init-c-safety.md)
