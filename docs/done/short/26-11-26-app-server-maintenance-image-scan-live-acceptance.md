---
type: done_short
status: done
project: app
created: 2026-11-26
campaign: server-maintenance
task_id: SM-08a
labels:
  - server-maintenance
---

# SM-08a — Живая registry-приёмка scan image и поставка CLI

**Commits:**
- app `39569c4` — "fix: configure database stand-ins with private image-scan configs"

## What Changed

- Добавлены публичные synthetic-image fixtures с immutable digest и compiled-CLI приёмка на Linux/amd64: 10 сценариев, включая application-layer/dev-dependency findings, clean OS/library inventory, platform, ошибки registry/DB, mismatch и cleanup после активного timeout.
- Исправлен неподдерживаемый Trivy image flag `--include-dev-deps`; обе inventory остаются обязательными. Docker build доверяет только checkout mount `/src` для VCS stamping.
- Опубликован [проверенный Linux CLI](https://github.com/luckyfoxdesign/vuelta-cli/actions/runs/45872713839/artifacts/15143581384), source `39569c4fd455e9e9c7261a757ce986310f314161`; download/checksum и buildinfo проверены независимо. Artifact доступен до 2026-12-26 18:06:14 UTC.
- SHA256 binary: `3c3722b618d11db9f81c33838c65c4b3f1a59350b7c16251736558b439c0bb0a`.
- [Evidence и контракт поставки](../../product/architecture/image-scan-live-acceptance.md) переданы SM-06c. DB/timeout stand-ins отделены от live registry evidence; arm64 image scan не означает приёмку arm64 CLI.
- Docker test/lint/build и оба CI-прогона прошли; lint повторён при закрытии — 0 issues. Production не использовался. Подключение проектов, расписания и rollout остаются SM-07/06d/09.

[Full plan](../long/26-11-26-app-server-maintenance-image-scan-live-acceptance.md)
