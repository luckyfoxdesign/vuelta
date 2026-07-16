**Commits:**
- app `0f70e40` — "fix: constrain GitHub token destination to approved origin"

---
type: task
status: done
project: app
created: 2026-07-16
area:
  - security
related_code:
  - app/internal/githubalerts/githubalerts.go
  - app/internal/config/config.go
related_docs:
  - docs/wip/SECURITY_AUDIT_FABLE5.md
source:
  kind: observation
---

# Constrain GitHub Token Destination

**Status:** done
**Last checked:** 2026-07-16
**Finding:** F5-HIGH-003

## Goal

Не допустить отправку GitHub/environment credentials на config-, redirect- или pagination-controlled origins и ограничить response resource usage.

## Context

`api_url` принимает произвольные scheme/host, `token_env` выбирает любую environment variable, а абсолютный `Link: rel=next` получает тот же Authorization header без same-origin проверки.

## Implementation Steps

1. Разрешить только exact approved HTTPS GitHub API origins без userinfo/downgrade.
2. Зафиксировать или строго allowlist-валидировать имя token environment variable.
3. Требовать same-origin для pagination и запретить credential-bearing cross-origin redirects.
4. Ограничить page count, response bytes и число decoded alerts.
5. Сохранить redacted errors без URL credentials/token values.

## Definition Of Done

- [x] Authorization отправляется только на approved HTTPS origin.
- [x] Cross-origin Link/redirect fail closed и не получает token.
- [x] HTTP, userinfo и неожиданные ports отклоняются.
- [x] Pagination/body имеют hard limits и context cancellation.
- [x] Ни один error/log не содержит фиктивный test token.

## Regression Tests

- [x] Два локальных `httptest.Server`: второй origin не получает Authorization через Link/redirect.
- [x] HTTP/userinfo/port validation table.
- [x] Page loop и oversized body завершаются bounded error.

## Verification

- `docker compose run --rm lint`
- `docker compose run --rm test`
- `docker compose run --rm race`

## Traceability

`16-07-26-app-constrain-github-token-destination` → F5-HIGH-003 → `Client.getJSON/apiURL/nextPage` → cross-origin token regression tests.

[Short summary](../short/16-07-26-app-constrain-github-token-destination.md)
