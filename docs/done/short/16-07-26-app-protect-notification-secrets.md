# Protect notification secrets

**Commits:**
- app `1b043fd` — "fix: protect notification credentials"

## What Changed

- Notification YAML now stores only fixed references to `VUELTA_NOTIFY_WEBHOOK_URL` and `VUELTA_NOTIFY_TELEGRAM_BOT_TOKEN`; arbitrary environment-variable names and the legacy inline credential fields are rejected.
- Webhook URLs and Telegram bot tokens are resolved only when a notification is sent. Missing variables return errors containing only the approved variable name.
- Config reads on Darwin/Linux now fail closed unless the path is a regular non-symlink file owned by the process UID with no permissions beyond `0600`; `O_NOFOLLOW` and identity rechecks protect the open/read boundary.
- The same secure reader protects both normal config loading and config-edit operations such as `project add`; unsupported operating systems fail explicitly.
- Transport errors redact resolved webhook URLs and Telegram tokens, and notification references remain outside snapshot policy hashes.
- Added mode, owner, symlink, delayed-lookup, redaction, schema, and snapshot regression coverage, plus empty credential placeholders in `.env.example`.

[Full plan](../long/16-07-26-app-protect-notification-secrets.md)
