**Commits:**
- app `4c20337` — "fix: isolate scanner input contexts"

---
type: task
status: done
project: app
created: 2026-07-17
area:
  - security
  - scanning
  - privacy
related_code:
  - app/internal/scanner
  - app/internal/scaninput
  - app/internal/scancontainer
  - app/internal/updater
  - app/internal/vulnscan
  - app/internal/sandbox
  - app/internal/gitpath
source:
  kind: observation
---

# Stage minimal allowlisted scan input contexts

**Status:** implemented
**Last checked:** 2026-07-17

## Goal

Не монтировать весь live repository в package/vulnerability scanner. Для каждой
scan stage создавать одноразовый read-only context только из необходимых,
tracked, allowlisted manifest/lock/policy files.

## Context

Текущие registered scans передают scanner container корень проекта read-only.
Read-only защищает от записи, но не от чтения `.env`, credentials, unrelated
source files и project-level tool configuration. Во время диагностики
`donutsvg` тот же результат Trivy был получен на временной копии только
`package.json` и `package-lock.json`; остальной repository scanner не требовал.

## Implementation Steps

1. Описать per-stage input contract: package candidate scanner, dependency CVE
   scanner, Docker manifest scanner и policy loader получают разные allowlists.
2. Собирать context из explicit repository-relative regular files с проверкой
   tracked status, ownership, size/count/depth limits, отсутствия symlink и
   canonical containment.
3. Никогда не включать `.env*`, credential-like names, `.git`, sockets,
   untracked/ignored files и parent directories. Project manager config
   включается только после explicit reviewed opt-in и фиксируется в snapshot.
4. Сохранять исходную относительную структуру, чтобы tools корректно связывали
   manifest и lockfile, но не копировать произвольные workspace directories.
5. Передавать in-memory context через stopped Docker loader без host bind mount;
   запускать отдельный final container read-only, а tmp/cache держать в tmpfs.
   Гарантировать bounded cleanup при success, failure и cancellation.
6. Хешировать точный input manifest и включать его в snapshot identity. Update
   revalidates те же files до любой mutation.
7. Обновить docs и diagnostics: CLI сообщает категории переданных файлов, но не
   выводит contents или secret-like paths.

## Definition Of Done

- [x] npm/Trivy scan получает только required manifest/lock inputs, а не root
  live repository.
- [x] `.env*`, credentials, `.git`, ignored/untracked files и symlinks не
  попадают в context даже при broad workspace allowlist.
- [x] Opt-in package-manager config имеет отдельную policy identity и не
  включается по умолчанию.
- [x] Input limits и cancellation не оставляют partial contexts.
- [x] Snapshot hash покрывает точный staged input manifest и contents.
- [x] Existing package/CVE results сохраняют parity на supported fixtures.

## Regression Tests

- Sentinel `.env`, credential file, socket, symlink и unrelated source file
  недоступны scanner fake/container.
- Изменение lockfile после scan инвалидирует snapshot; изменение unrelated
  source file не меняет package-scan identity.
- Oversized/count/depth inputs fail closed до container start.

## Related

- Scanner images: `17-07-26-app-self-contained-package-scanner-images.md`

[Short summary](../short/17-07-26-app-minimal-scan-input-contexts.md)
