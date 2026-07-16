---
type: task
status: todo
project: app
created: 2026-07-16
area:
  - security
related_code:
  - app/internal/config/config.go
  - app/internal/notify/notify.go
  - app/cmd/vuelta/main.go
related_docs:
  - docs/wip/SECURITY_AUDIT_FABLE5.md
source:
  kind: observation
---

# Protect Notification Secrets

**Status:** todo, not started  
**Finding:** F5-MED-007

## Goal

Убрать raw notification credentials из YAML и fail closed при небезопасном storage/ownership policy.

## Context

Webhook URL и Telegram bot token хранятся inline. Config с permissions шире `0600` вызывает только warning; parent ownership, ACL и symlink policy не проверяются.

## Implementation Steps

1. Заменить raw fields на фиксированные environment variable references.
2. До чтения secret references проверять: config — regular file (не symlink), owner совпадает с process uid, mode не шире `0600`; нарушение — fatal error.
3. Явно ограничить support Unix-like системами (Windows не является build target).
4. Сохранить URL/error redaction и исключить credentials из logs/snapshots/args.
5. Обновить `.env.example` только placeholder variable names, без values.

## Definition Of Done

- [ ] YAML не содержит webhook/bot token values.
- [ ] Unsafe config file mode/owner/symlink является fatal error, а не warning.
- [ ] Notification requests получают credential только в момент отправки.
- [ ] Errors/tests никогда не содержат фиктивные secret values.

## Regression Tests

- Temp config modes `0600`/`0644` и symlink cases.
- Fake HTTP transport проверяет redaction.
- Snapshot/log serialization не включает credentials.

## Deferred

Parent directory ownership/ACL policy, credential-provider abstraction и Windows ACL policy вынесены в optional подзадачу `docs/backlog/todo/security/16-07-26-app-notification-secrets-extended-policy.md`.

## Traceability

`16-07-26-app-protect-notification-secrets` → F5-MED-007 → `config.Load/PermissionWarning` and notifier → permission/redaction tests.
