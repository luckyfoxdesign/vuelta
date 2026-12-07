---
type: architecture
status: draft
created: 2026-11-24
campaign: server-maintenance
labels:
  - server-maintenance
---

# Server maintenance — безопасное обслуживание сервера и приложений

Общая метка `server-maintenance`; ID SM-01–SM-10 обозначают этапы, а не priority. У SM-06 три существующие подзадачи. Сверено 2026-11-26: в `traefik-apps` закрыты SM-01, SM-02, SM-03 (включая production rollout) и SM-10; у SM-02 остаётся отдельная задача offline-копии age identity. В Vuelta закрыты SM-04 и реализация SM-08; живая registry-приёмка и поставка нового CLI вынесены в SM-08a. Состояния остальных этапов определяются их задачами.

| ID | Задача | Владелец | Зависимости |
|---|---|---|---|
| [SM-01](../../../../../traefik-apps/docs/done/short/24-11-26-server-maintenance-inventory.md) | Инвентарь сервера и приложений — закрыта | traefik-apps | нет |
| [SM-02](../../../../../traefik-apps/docs/done/short/23-11-26-backup-full-restore-drill.md) | Проверка восстановления бэкапов — закрыта с ограничениями | traefik-apps | нет |
| [SM-03](../../../../../traefik-apps/docs/done/short/24-11-26-server-maintenance-host-container-monitoring.md) | Мониторинг хоста и контейнеров — закрыта | traefik-apps | SM-01 |
| [SM-04](../../../done/long/03-10-26-app-vulnerability-focus.md) | Vuelta: JSON/CI, fix и сокращение функций | vuelta | нет |
| [SM-05](../../../../../maintenance-worker-workspace/docs/backlog/todo/server-maintenance/03-10-26-app-03-self-hosted-renovate.md) | Renovate с ручным merge на пилоте | maintenance-worker-workspace | SM-07 |
| [SM-06a](../../../../../maintenance-worker-workspace/docs/backlog/todo/server-maintenance/03-10-26-app-05-renovate-failures-to-issues.md) | Красные Renovate PR → Issues | maintenance-worker-workspace | SM-05 |
| [SM-06b](../../../../../maintenance-worker-workspace/docs/backlog/todo/server-maintenance/03-10-26-app-06-routine-fix-flow.md) | Fix routine и безопасный PR | maintenance-worker-workspace | SM-06a, SM-07 |
| [SM-06c](../../../../../maintenance-worker-workspace/docs/backlog/todo/server-maintenance/03-10-26-app-07-vulnerability-scan.md) | Ежедневный scan → Issues → fix | maintenance-worker-workspace | SM-04, SM-07 |
| [SM-06d](../../../../../maintenance-worker-workspace/docs/backlog/todo/server-maintenance/26-11-26-app-server-maintenance-pilot-activation.md) | Сквозная приёмка, расписания и активация одного пилота | maintenance-worker-workspace | SM-05, SM-06a/b/c, SM-07, SM-08a; финальная сверка после SM-09 |
| [SM-07](../../../../../maintenance-worker-workspace/docs/backlog/todo/server-maintenance/24-11-26-app-server-maintenance-project-readiness.md) | Готовность проектов к подключению | maintenance-worker-workspace | SM-01 для реального пилота |
| [SM-08](../../../done/long/24-11-26-app-server-maintenance-image-digest-scanning.md) | Скан готовых образов по immutable digest — закрыта | vuelta | SM-04 |
| [SM-08a](../../../done/short/26-11-26-app-server-maintenance-image-scan-live-acceptance.md) | Живая registry-приёмка и поставка CLI — закрыта | vuelta | SM-08 |
| [SM-09](../../../../../traefik-apps/docs/backlog/todo/server-maintenance/24-11-26-server-maintenance-deploy-rollback-pilot.md) | Пилот деплоя и отката | traefik-apps | SM-01, SM-02, SM-03, SM-07, SM-08a |
| [SM-09b](../../../../../traefik-apps/docs/backlog/todo/server-maintenance/26-11-26-server-maintenance-stateless-rollout.md) | Последовательное подключение остальных stateless-проектов all-apps | traefik-apps | SM-09, SM-06d; repo-local readiness |
| [SM-09c](../../../../../traefik-apps/docs/backlog/todo/server-maintenance/26-11-26-server-maintenance-stateful-rollout.md) | Stateful-проекты: restore/migrations, пилот и последовательное подключение | traefik-apps | SM-09, SM-06d; offline recovery, repo-local data gates |
| [SM-10](../../../../../traefik-apps/docs/done/short/24-11-26-server-maintenance-host-update-runbook.md) | Регламент обновлений ОС, Docker и edge — закрыта | traefik-apps | SM-01, SM-02, SM-03 |
| [SM-02 follow-up](../../../../../traefik-apps/docs/backlog/todo/25-11-26-backup-identity-offline-copy.md) | Offline-копия recovery identity — выполняет владелец | traefik-apps | SM-02; prerequisite перед production-миграциями SM-09c |

## Порядок

1. Серверная основа SM-01/02/03/10 и Vuelta SM-04/08 выполнены; перед реальными операциями учитывать ограничения restore drill и актуальность evidence.
2. SM-07: подготовить один пилот по инвентарю (lockfile, Docker verify, CI, health/smoke) и задачи остальных приложений. Независимо — SM-08a: живой scan image и проверенный CLI artifact.
3. Для готового пилота — SM-05 и SM-06a; после поставки CLI — SM-06c с полным image scan и CI/production digest. Merge сначала ручной; partial/error не закрывает Issues.
4. SM-06b добавляет routine/fix-PR, используя готовый `vuelta fix`. Worker остаётся без production-доступа.
5. SM-06d активирует обслуживание одного пилота и подтверждает реальные расписания. После backup/health/CI/image gates — SM-09: выпуск, отказ кандидата и rollback одного stateless-сервиса на `all-apps`. Затем финальный шаг SM-06d проверяет новый production-export; SM-09 не ждёт закрытия этого финального шага, циклической зависимости нет.
6. SM-09b подключает остальные stateless-проекты волнами до 3 проектов, deploy по одному; SM-09c отдельно доказывает восстановление данных/миграции на stateful-пилоте и подключает оставшиеся stateful-проекты последовательно. Обоим этапам нужны repo-local задачи из SM-07/09; конечный охват сверяется с полным разрешённым inventory, blocked не считается завершённым подключением.

## Конечный результат на all-apps

Обслуживаются работающие проекты: мониторинг и бэкапы сервера, регулярные
dependency PR, ежедневные vulnerability scans с привязкой к работающему digest,
fix-PR и контролируемые выпуски с откатом. По текущей архитектуре worker/Renovate
работают в GitHub Actions, routines — в облаке; на `all-apps` работают приложения,
серверный мониторинг и отдельно выбранный в SM-09 deploy-механизм. Размещение
всего worker на production-сервере этим планом не предусмотрено.

## Границы

Vuelta — vulnerability scan/fix; Renovate — плановые PR; worker — GitHub Issues/routines без production-доступа; traefik-apps — сервер/мониторинг и отдельно выбранный процесс деплоя. Проверки поведения и миграций принадлежат приложениям.

Старую задачу Vuelta `31-07-26-app-zero-edit-deploy-production-acceptance.md` автоматически не запускать: её судьба определяется фазой 3 SM-04, выбранный новый deploy-путь проверяет SM-09. Linux/amd64 scanner acceptance уже отмечена выполненной; оставшаяся Linux/arm64 нужна только для такой целевой платформы. Adaptive-scanner-memory-budget остаётся отдельной задачей при подтверждённом дефиците ресурсов.

Внешний uptime-monitor требует пересмотра прежнего решения владельца; локальный монитор не уведомляет о полном падении хоста. Эти задачи не разрешают читать секреты и не запускают production-изменения.
