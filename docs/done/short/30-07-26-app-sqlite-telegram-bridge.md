# SQLite-backed Telegram bridge

**Commits:**
- app `e791010` — "feat: add SQLite Telegram bridge"

## What Changed

- Added the separate `vuelta-telegram-bridge` binary with bounded Telegram
  long polling, exact private chat/user authorization, concise operation
  messages, and persisted update cursors.
- Extended the machine-owned SQLite contract with recoverable outbox leases,
  retries, delivery/message IDs, safe status/details views, and bounded
  retention without giving delivery ownership of operation state.
- Added closed typed `/scan`, `/update`, `/deploy`, and `/rollback` requests,
  plus one-time migration approvals bound to the exact delivered prompt.
- Removed the legacy direct Telegram/webhook notifier from Vuelta core and
  moved all transport credentials and presentation into the bridge boundary.
- Added hardened systemd configuration, environment placeholders, production
  documentation, and Docker test/race/lint coverage.

[Full plan](../long/30-07-26-app-sqlite-telegram-bridge.md)
