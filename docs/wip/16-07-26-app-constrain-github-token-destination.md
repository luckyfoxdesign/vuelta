---
type: task
status: todo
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

**Status:** todo, not started  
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

- [ ] Authorization отправляется только на approved HTTPS origin.
- [ ] Cross-origin Link/redirect fail closed и не получает token.
- [ ] HTTP, userinfo и неожиданные ports отклоняются.
- [ ] Pagination/body имеют hard limits и context cancellation.
- [ ] Ни один error/log не содержит фиктивный test token.

## Regression Tests

- Два локальных `httptest.Server`: второй origin не получает Authorization через Link/redirect.
- HTTP/userinfo/port validation table.
- Page loop и oversized body завершаются bounded error.

## Traceability

`16-07-26-app-constrain-github-token-destination` → F5-HIGH-003 → `Client.getJSON/apiURL/nextPage` → cross-origin token regression tests.
