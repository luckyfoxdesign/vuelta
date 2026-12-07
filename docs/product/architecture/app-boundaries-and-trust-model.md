---
type: architecture
status: done
project: app
created: 2026-07-19
area:
  - architecture
  - security
  - configuration
source:
  kind: discussion
---

# Границы проекта и модель доверия scan/fix

**Актуализировано:** 2026-12-06, SM-04.6.

Vuelta — one-shot CLI оператора: сканирует известные уязвимости и исправляет
проверенные находки. Плановые обновления, scheduler, Telegram, SQLite,
тесты проекта, коммиты, push и деплой принадлежат потребителю.
Актуальное назначение: [vulnerability focus](vulnerability-focus.md).

## Доверие

Оператор задаёт machine config и явно доверенные Docker endpoints.
Файлы проекта, ответы registry и вывод процессов считаются недоверенными.
Проверяются точный executable/socket, идентичность daemon и необходимые
security capabilities; ambient Docker context не даёт права исполнения.
Секреты не записываются в YAML, отчёты или контейнеры; допускаются только
фиксированные имена переменных для read-only GitHub API клиента.

Конфиги принадлежат оператору: private permissions, regular files, owner
checks и строгая структурная валидация. Компрометация машины оператора не
входит в модель угроз; подпись/каталог распространяемых конфигов не нужны.

## Scan

`scan --read-only` читает только tracked allowlisted manifest/lock, Docker и
policy inputs и ничего не пишет в проект. Обычный scan может выполнить
reviewable onboarding `.vuelta.yaml` + exact `/.vuelta/` ignore и записать
bounded report/image drift в `.vuelta/`. Snapshot и SQLite не создаются.

Сканеры получают bounded in-memory archive через stopped loader/container,
без mount живого checkout. Контейнеры read-only, с ограничениями ресурсов и
точным registry egress allowlist. Ошибка/таймаут возвращает failed/partial,
а не чистый результат. Находки завершённых независимых стадий сохраняются.
Скан referenced base/runtime images не доказывает безопасность всех слоёв
собранного приложения. Unresolved image references — видимые structured skips.

## Fix

`fix` сканирует текущие inputs, строит conservative plan без snapshot,
меняет минимальную приватную копию в hardened non-root контейнере без
lifecycle scripts и проверяет кандидата. Обратно допускаются только
проверенные manifest/lock или ссылки на образы. Проверки symlink, hardlink,
owner, file identity и changed paths сохраняются; отказ/непроверенный
кандидат не получает права на запись. После copyback требуется rescan.
Отказ финального rescan — partial, даже если файлы уже исправлены.

Dependabot (SM-04.6): алерт даёт диапазон, а не установленную версию, и не
видит незапушенную копию. Поэтому `fix` чинит только при ровно одной числовой
версии пакета в lockfile внутри диапазона алерта. Кандидат проверяется
локально: версия вне диапазона, а каждая новая в lockfile `package@version`
сверяется с GitHub advisory database (`GET /advisories?affects=`, не больше
100, fail closed). Это единственный новый исходящий поток: имена и версии
изменённых пакетов уходят на тот же approved GitHub origin, что и
Dependabot-скан. Финальный rescan показывает открытый алерт до push.

Никакой команды исполнения тестов проекта, commit/push, workflow dispatch
или deploy в активном CLI нет. Деплой/gateway сохранены как reference в
`app/attic/`, исключённом из активного Go module traversal.

## Project и machine config

Target выбирается exact cwd/`--directory`, configured name или explicit `--all`;
нет parent walk или неявного обхода соседей. Project config контролирует
только собственную workspace policy. Machine config сохраняет Docker trust,
egress, toolchain overrides и выбор источника уязвимостей. Совпадающая
legacy workspace не подменяет project-local policy; допускается только
machine-owned toolchain override. Project команды не мигрируют machine config.

Schema 1 продолжает структурно читать legacy verification/Git/orchestration
поля для совместимости, но профили тестов не обнаруживаются, не одобряются
и не исполняются. `update.egress` и `update.toolchain_profiles` остаются
настройками контейнерного ремонта. Новая схема и миграция не требуются.

## Пределы и дальнейшая работа

Точный Docker endpoint, fail-closed egress, tracked allowlisted inputs,
container-only mutation, disabled scripts, проверка кандидата и safe copyback
обязательны. Host package managers и выполнение кода проекта не допускаются.
Native Linux Engine/arm64 и memory-budget acceptance остаются отдельными
задачами; успешный macOS/Ubuntu smoke не заменяет всю матрицу.
