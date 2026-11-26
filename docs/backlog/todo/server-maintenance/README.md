---
type: architecture
status: draft
created: 2026-11-24
campaign: server-maintenance
labels:
  - server-maintenance
---

# Server maintenance — безопасное обслуживание сервера и приложений

Общая метка `server-maintenance`; ID SM-01–SM-10 обозначают этапы, а не priority. У SM-06 три существующие подзадачи. SM-04 закрыта 2026-11-25; состояния остальных этапов определяются их задачами.

| ID | Задача | Владелец | Зависимости |
|---|---|---|---|
| [SM-01](../../../../../traefik-apps/docs/backlog/todo/server-maintenance/24-11-26-server-maintenance-inventory.md) | Инвентарь сервера и приложений | traefik-apps | нет |
| [SM-02](../../../../../traefik-apps/docs/wip/23-11-26-backup-full-restore-drill.md) | Проверка восстановления бэкапов | traefik-apps | нет |
| [SM-03](../../../../../traefik-apps/docs/backlog/todo/server-maintenance/24-11-26-server-maintenance-host-container-monitoring.md) | Мониторинг хоста и контейнеров | traefik-apps | SM-01 |
| [SM-04](../../../done/long/03-10-26-app-vulnerability-focus.md) | Vuelta: JSON/CI, fix и сокращение функций | vuelta | нет |
| [SM-05](../../../../../maintenance-worker-workspace/docs/backlog/todo/server-maintenance/03-10-26-app-03-self-hosted-renovate.md) | Renovate с ручным merge на пилоте | maintenance-worker-workspace | SM-07 |
| [SM-06a](../../../../../maintenance-worker-workspace/docs/backlog/todo/server-maintenance/03-10-26-app-05-renovate-failures-to-issues.md) | Красные Renovate PR → Issues | maintenance-worker-workspace | SM-05 |
| [SM-06b](../../../../../maintenance-worker-workspace/docs/backlog/todo/server-maintenance/03-10-26-app-06-routine-fix-flow.md) | Fix routine и безопасный PR | maintenance-worker-workspace | SM-06a, SM-07 |
| [SM-06c](../../../../../maintenance-worker-workspace/docs/backlog/todo/server-maintenance/03-10-26-app-07-vulnerability-scan.md) | Ежедневный scan → Issues → fix | maintenance-worker-workspace | SM-04, SM-07 |
| [SM-07](../../../../../maintenance-worker-workspace/docs/backlog/todo/server-maintenance/24-11-26-app-server-maintenance-project-readiness.md) | Готовность проектов к подключению | maintenance-worker-workspace | SM-01 для реального пилота |
| [SM-08](../../../done/long/24-11-26-app-server-maintenance-image-digest-scanning.md) | Скан готовых образов по immutable digest — закрыта | vuelta | SM-04 |
| [SM-08a](../../../done/short/26-11-26-app-server-maintenance-image-scan-live-acceptance.md) | Живая registry-приёмка и поставка CLI — закрыта | vuelta | SM-08 |
| [SM-09](../../../../../traefik-apps/docs/backlog/todo/server-maintenance/24-11-26-server-maintenance-deploy-rollback-pilot.md) | Пилот деплоя и отката | traefik-apps | SM-01, SM-02, SM-03, SM-07, SM-08 |
| [SM-10](../../../../../traefik-apps/docs/backlog/todo/server-maintenance/24-11-26-server-maintenance-host-update-runbook.md) | Регламент обновлений ОС, Docker и edge | traefik-apps | SM-01, SM-02, SM-03 |

## Порядок

1. SM-01 и существующая SM-02; параллельно фаза 1 SM-04.
2. По инвентарю — SM-03, SM-07; подготовка регламента SM-10.
3. Для готового пилота — SM-05 и SM-06a; после JSON/CI — скан SM-06c. Merge сначала ручной.
4. Фаза 2 SM-04 и SM-06b дают исправления; SM-08 и его потребление в SM-06c — скан полного образа.
5. После backup/health/CI/image gates — SM-09 одного сервиса, затем отдельные repo-local задачи подключения остальных.

## Границы

Vuelta — vulnerability scan/fix; Renovate — плановые PR; worker — GitHub Issues/routines без production-доступа; traefik-apps — сервер/мониторинг и отдельно выбранный процесс деплоя. Проверки поведения и миграций принадлежат приложениям.

Старую задачу Vuelta `31-07-26-app-zero-edit-deploy-production-acceptance.md` автоматически не запускать: её судьба определяется фазой 3 SM-04, выбранный новый deploy-путь проверяет SM-09. Linux/amd64 scanner acceptance уже отмечена выполненной; оставшаяся Linux/arm64 нужна только для такой целевой платформы. Adaptive-scanner-memory-budget остаётся отдельной задачей при подтверждённом дефиците ресурсов.

Внешний uptime-monitor требует пересмотра прежнего решения владельца; локальный монитор не уведомляет о полном падении хоста. Эти задачи не разрешают читать секреты и не запускают production-изменения.
