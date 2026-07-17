---
type: task
status: todo
project: app
created: 2026-07-17
area:
  - cli
  - scanning
  - observability
  - security
related_code:
  - app/cmd/vuelta
  - app/internal/scheduler
  - app/internal/updater
  - app/internal/vulnscan
  - app/internal/dockerexec
  - app/internal/logging
related_docs:
  - docs/done/long/15-07-26-app-cli-ux-redesign-c-scan-snapshots.md
source:
  kind: observation
---

# Report scan stages and safe actionable diagnostics

**Status:** todo, not started
**Last checked:** 2026-07-17

## Goal

Сделать package и vulnerability scans независимыми observable stages. При
частичном сбое сохранять успешные findings и выдавать безопасную actionable
причину вместо общего `docker command failed` или противоречивого `clean`.

## Context

В живом scan Trivy успешно нашёл две CVE, после чего npm scanner упал. Human
output сообщил target `failed`, а отдельный vulnerability-only запуск напечатал
`clean (2 vulnerabilities)`. Docker boundary намеренно скрывает argv/output,
но вместе с потенциально чувствительными данными скрывает exit code и полезную
ошибку `Permission denied`.

Ранее реализованные partial results относятся главным образом к batch targets.
Нужна такая же формальная модель внутри одного target.

## Implementation Steps

1. Ввести stage results для preflight, vulnerability scan, candidate scan,
   release-age verification и snapshot creation со статусами
   `succeeded|failed|skipped|not_requested`.
2. Определить overall states (`ready`, `clean`, `findings`, `partial`, `failed`)
   без противоречий. Наличие vulnerability не может отображаться как `clean`.
3. Сохранять успешные CVE/candidate results при независимом stage failure.
   Snapshot создаётся только если все обязательные package/update gates
   успешны; partial result не должен становиться применимым snapshot.
4. Расширить hardened command errors безопасными полями: operation/stage,
   normalized reason, exit code, timeout/cancellation/output-limit category и
   bounded redacted stderr tail. Не включать environment, credentials, project
   contents или uncontrolled full command.
5. Добавить stable error codes/hints для endpoint, egress, image/platform,
   permission/user, unsupported tool flag, parse и policy failures.
6. Синхронизировать human/JSON output, exit-code precedence, scheduler policy и
   structured logs. JSON всегда остаётся валидным при partial result.

## Definition Of Done

- [ ] Успешные vulnerability findings сохраняются, если candidate stage упал.
- [ ] `clean` означает отсутствие findings/candidates и успешность всех
  requested stages.
- [ ] Partial target имеет отдельный status и per-stage details в human/JSON.
- [ ] Snapshot не создаётся после failed/unverified mandatory gate.
- [ ] Container failure показывает safe category, exit code и actionable hint;
  секреты и unbounded output не раскрываются.
- [ ] Batch partial и per-target stage partial имеют согласованную семантику и
  документированный exit-code precedence.

## Regression Tests

- Trivy success + package failure, package success + Trivy failure, both
  success, both clean и both failed.
- Redaction fixtures со credential-like stderr и oversized output.
- Human/JSON golden tests исключают `clean` рядом с vulnerabilities.

## Related

- Existing batch contract:
  `docs/done/long/15-07-26-app-cli-ux-redesign-c-scan-snapshots.md`

