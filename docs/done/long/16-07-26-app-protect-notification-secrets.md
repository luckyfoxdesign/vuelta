**Commits:**
- app `1b043fd` — "fix: protect notification credentials"

---
type: task
status: done
project: app
created: 2026-07-16
area:
  - security
related_code:
  - app/internal/config/config.go
  - app/internal/config/config_file_unix.go
  - app/internal/configinit/edit.go
  - app/internal/notify/notify.go
  - app/cmd/vuelta/main.go
  - app/config.example.yaml
  - app/.env.example
related_docs:
  - docs/wip/SECURITY_AUDIT_FABLE5.md
source:
  kind: observation
---

# Protect Notification Secrets

**Status:** done
**Last checked:** 2026-07-17
**Finding:** F5-MED-007

## Goal

Убрать raw notification credentials из YAML и fail closed при небезопасном storage/ownership policy.

## Context

Webhook URL и Telegram bot token хранились inline. Config с permissions шире `0600` вызывал только warning; ownership и symlink policy не проверялись.

## Implementation Steps

1. Заменить raw fields на фиксированные environment variable references.
2. До чтения secret references проверять: config — regular file (не symlink), owner совпадает с process uid, mode не шире `0600`; нарушение — fatal error.
3. Явно ограничить support Unix-like системами (Windows не является build target).
4. Сохранить URL/error redaction и исключить credentials из logs/snapshots/args.
5. Обновить `.env.example` только placeholder variable names, без values.

## Definition Of Done

- [x] YAML не содержит webhook/bot token values.
- [x] Unsafe config file mode/owner/symlink является fatal error, а не warning.
- [x] Notification requests получают credential только в момент отправки.
- [x] Errors/tests никогда не содержат фиктивные secret values.

## Regression Tests

- [x] Temp config modes `0600`/`0644`, owner mismatch и symlink cases.
- [x] Fake HTTP transport проверяет redaction webhook URL и Telegram token.
- [x] Snapshot policy hash не включает notification references; resolved credentials не сохраняются в notifier config.

## Verification

- `docker compose run --rm lint`
- `docker compose run --rm test`
- `docker compose run --rm race`
- `docker compose run --rm -e CGO_ENABLED=0 -e GOOS=darwin -e GOARCH=arm64 build go build ./...`

## Deferred

Parent directory ownership/ACL policy, credential-provider abstraction и Windows ACL policy вынесены в optional подзадачу `docs/backlog/todo/security/16-07-26-app-notification-secrets-extended-policy.md`.

## Traceability

`16-07-26-app-protect-notification-secrets` → F5-MED-007 → `config.Load/ReadSecureFile` and notifier → permission/ownership/symlink/redaction tests.

[Short summary](../short/16-07-26-app-protect-notification-secrets.md)
