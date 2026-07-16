---
type: task
status: done
project: app
created: 2026-07-16
area:
  - security
related_code:
  - app/compose.yml
  - app/internal/repopolicy/compose_images_test.go
  - app/README.md
  - app/PROJECT_MAP.md
related_docs:
  - docs/wip/SECURITY_AUDIT_FABLE5.md
source:
  kind: observation
---

**Commits:**
- app `bd375cc` — "fix: pin lint image digest"

# Pin Lint Image Digest

**Status:** done
**Finding:** F5-LOW-011

## Goal

Исключить mutable-tag substitution для developer lint container.

## Context

Lint service использует `golangci/golangci-lint:v2.12.2-alpine` без exact digest и получает writable repository bind mount.

## Implementation Steps

1. Получить current official multi-platform digest безопасным approved process.
2. Pin reference как tag + `@sha256:<digest>`.
3. Документировать controlled digest refresh/provenance check.
4. Добавить static policy check для externally pulled development images.

## Definition Of Done

- [x] Lint image имеет exact SHA-256 digest.
- [x] Digest соответствует документированному official artifact/platform policy.
- [x] Все non-local-build services проверяются одной static rule.
- [x] Обновление digest является явным reviewable change.

## Regression Tests

- Static Compose parser отклоняет mutable tag и placeholder digest.
- Exact 64-hex SHA-256 reference принимается.

## Traceability

`16-07-26-app-pin-lint-image-digest` → F5-LOW-011 → `app/compose.yml` lint service → static digest validation test.

[Short summary](../short/16-07-26-app-pin-lint-image-digest.md)
