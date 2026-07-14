# Локальный режим обновления пакетов без Git и Docker

**Commits:**
- app `0118e65` — "feat: add local direct package updates"

## What Changed

- Добавлен отдельный `vuelta package local scan|update` без Git и Docker.
- Запись требует `--apply`; поддержан `--dry-run`, отдельный allowlist-policy,
  безопасный PATH-only запуск и отказ от lifecycle scripts по умолчанию.
- Добавлены проверки manifest/lock, конфигов менеджера, argv, allowlist и
  backup/restore, а также документация и тесты.

[Full plan](../long/14-07-26-app-local-direct-package-updates.md)
