---
type: idea
status: draft
project: app
created: 2026-07-16
area:
  - security
related_code:
  - app/internal/config/config.go
  - app/internal/notify/notify.go
related_docs:
  - docs/wip/SECURITY_AUDIT_FABLE5.md
  - docs/done/long/16-07-26-app-protect-notification-secrets.md
source:
  kind: observation
---

# Notification Secrets Extended Policy (Optional)

**Status:** todo, optional follow-up
**Parent:** `16-07-26-app-protect-notification-secrets` (F5-MED-007)

## Goal

Расширить базовую secret storage policy: parent directory checks, credential-provider abstraction и Windows ACL support.

## Context

Вынесено из основной задачи: после переноса секретов в env и fatal check на file mode/owner/symlink остаточный риск — небезопасный parent directory и платформы за пределами Unix. Windows не является build target, credential provider избыточен для фиксированных env-переменных.

## Implementation Steps

1. Валидировать ownership и writability parent directories config file.
2. Проверять POSIX ACL, расширяющие доступ сверх mode.
3. Ввести credential-provider abstraction (keychain/secret manager) вместо прямых env-переменных.
4. Если появится Windows build target — определить эквивалентную ACL policy.

## Definition Of Done

- [ ] Небезопасный parent directory (owner/writability) — fatal error.
- [ ] ACL, расширяющий доступ к config, детектируется.
- [ ] Credential provider опционален и не ломает env-based flow.

## Regression Tests

- Temp directory tree с unsafe parent ownership/mode отклоняется.
- Fake credential provider проверяет lookup и redaction.

## Traceability

`16-07-26-app-notification-secrets-extended-policy` → F5-MED-007 (deferred scope) → `config.Load` and notifier → parent/ACL policy tests.

## Scope decision — SM-04.13, 2026-11-25

Withdrawn from the active Vuelta scope by [vulnerability focus](../product/architecture/vulnerability-focus.md). Vuelta now exposes scan/fix and configuration helpers. Project verification, scheduled updates, notifications and deployment belong to the consumer (maintenance-worker); deployment reference code is retained in `app/attic/`. Historical requirements below/above do not authorize rebuilding these features in Vuelta.
