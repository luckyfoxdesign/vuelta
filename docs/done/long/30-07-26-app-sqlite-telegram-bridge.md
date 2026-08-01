**Commits:**
- app `e791010` — "feat: add SQLite Telegram bridge"

---
type: task
status: todo
project: app
created: 2026-07-30
area:
  - telegram
  - notifications
  - approvals
  - sqlite
  - queue
  - operations
related_code:
  - app/cmd/vuelta-telegram-bridge
  - app/internal/history
  - app/internal/telegrambridge
  - app/internal/logging
  - app/internal/config
  - app/deploy
  - app/README.md
  - app/PROJECT_MAP.md
related_docs:
  - docs/done/long/30-07-26-app-resource-conscious-update-workflow.md
  - docs/done/long/30-07-26-app-github-built-blue-green-deploy.md
source:
  kind: discussion
---

# SQLite-backed Telegram bridge

## Goal

Provide a Telegram control surface without coupling Vuelta core to Telegram:

```text
Vuelta scan/update/deploy
→ writes operation events and outbox rows to SQLite
→ Telegram bridge reads the outbox
→ sends or edits a concise Telegram message
```

And in the other direction:

```text
operator presses a button or sends an allowlisted command
→ Telegram bridge authenticates the user and chat
→ writes a typed command or approval decision to SQLite
→ Vuelta validates and consumes it
→ Vuelta writes the resulting events back to SQLite
```

The bridge is an interface over Vuelta's database contract. It is not allowed
to scan projects, call GitHub update workflows, control Docker or deploy
containers directly.

## Why this is separate

Vuelta must remain usable without Telegram. Telegram can be unavailable,
replaced or disabled without changing scan, update or deploy behavior.

The bridge alone knows:

- Telegram Bot API endpoints;
- the bot token;
- allowed Telegram chat and user IDs;
- Telegram update offsets, message IDs and delivery retries;
- button and command presentation.

Vuelta alone owns:

- project and operation state;
- dependency and release candidates;
- GitHub update/deploy job state;
- approval requirements;
- command validation;
- Docker and deployment execution.

## Database boundary

The shared SQLite contract contains:

```text
operations
operation_events
notification_outbox
approval_requests
operator_commands
notification_deliveries
```

Vuelta writes operation state, safe events, outbox rows and approval requests.
The bridge may write only:

- delivery leases, attempts and Telegram message IDs;
- the last acknowledged Telegram update ID;
- allowlisted typed operator commands;
- approve/reject decisions for existing approval IDs.

The bridge cannot update operation status, candidate versions, image digests,
migration paths or final results.

SQLite uses short transactions, a bounded busy timeout and one delivery lease
per outbox item. Event IDs, Telegram update IDs and command idempotency keys
prevent duplicate messages and duplicate commands after crashes or retries.

## Runtime model

Run a small dedicated `vuelta-telegram-bridge` process under systemd.

Use Telegram long polling so the server does not expose a new public webhook.
The process:

1. receives only message and callback-query updates;
2. drains committed outbox events;
3. waits with bounded timeouts when idle;
4. uses bounded memory, response sizes and retry backoff;
5. shuts down cleanly without losing the last acknowledged update ID.

The service uses the same protected machine-state directory as the SQLite
contract. It has no Docker socket, project checkout, GitHub token, GHCR token
or production application credentials.

## Telegram experience

Prefer one message per operation and edit it as stages advance:

```text
api · deploy 72d4c8a

✅ release verified
✅ image downloaded
⏳ starting candidate
○ health check
○ traffic switch
```

Important failure, completion and approval events may send a new alert.
Routine progress should edit the existing message rather than flood the chat.

Initial commands:

```text
/status
/scan PROJECT
/update PROJECT
/deploy PROJECT
/rollback PROJECT
/details OPERATION_ID
```

Commands do not contain shell fragments. The bridge maps valid input to a
closed command type and stable project/operation identifier before writing the
queue. Vuelta performs all final authorization and state checks.

## Migration approval

When Vuelta records `migration_approval_required`, the bridge shows:

```text
⚠️ api · migration approval required

Commit: 72d4c8a
Image: sha256:…
Changed migrations:
- 024_add_user_timezone.sql

Downtime: required / not required / unknown
Backup gate: ready / blocked

[Approve exact release] [Reject] [Details]
```

Callback data contains only an opaque approval ID and action. The bridge looks
up the authoritative details in SQLite.

Before writing a decision, the bridge verifies:

- exact private chat ID;
- exact allowed user ID;
- approval is pending and unexpired;
- callback message belongs to the same approval;
- the decision has not already been recorded.

The decision remains bound to the project, commit, image digest and migration
set stored by Vuelta. Free-form words such as `yes` are accepted only as a
reply to one current approval prompt and resolve to that opaque approval ID.
Ambiguous standalone text never approves anything.

## Logs and details

Do not copy all raw logs to SQLite or Telegram.

Raw project tests, container output and application logs may contain tokens,
connection strings, user data or very large output. They remain in bounded,
protected local log storage.

SQLite contains:

- typed stage and failure codes;
- short redacted messages;
- timestamps and operation identifiers;
- bounded redacted excerpts produced by the owning Vuelta boundary;
- a private local log reference where useful.

`/details` shows structured events and a bounded safe excerpt. It may provide a
GitHub Actions URL for runner logs. The bridge never reads arbitrary paths and
never forwards an unrestricted local log file.

## Delivery and failure behavior

- Outbox delivery is at least once; Telegram message/update IDs make it
  effectively idempotent for the operator.
- A Telegram outage leaves rows pending and does not block scan, update,
  deploy or rollback.
- Delivery retries use bounded exponential backoff.
- Permanent Telegram errors move only the delivery to `failed`; operation
  state remains unchanged.
- The bridge records its own safe health event without creating a notification
  loop.
- Old delivered outbox rows, delivery attempts and safe excerpts have bounded
  retention; durable operation history remains.

## Security

- Bot token is read only from the fixed approved environment variable and is
  never stored in YAML, SQLite, logs or messages.
- Use one private chat and an exact user/chat allowlist for control commands.
- Reject group, channel, forwarded, edited, bot-authored and unauthorized
  messages for state-changing actions.
- Treat all Telegram text and callback data as untrusted input.
- Never place a command, path, URL, image reference or migration name from
  Telegram directly into shell argv.
- Approval and command IDs are opaque, one-time, expiring and auditable.
- Rate-limit commands and approval attempts.

## Implementation steps

1. Finalize the versioned SQLite event/outbox/approval/command contract shared
   with the update and deploy tasks.
2. Separate the existing outbound Telegram code from Vuelta pipeline
   execution and remove direct notification calls from core paths.
3. Add the dedicated bridge binary with long polling, bounded HTTP behavior
   and systemd service/timer examples.
4. Implement outbox leasing, retry, message creation/editing, delivery
   idempotency and retention.
5. Implement exact chat/user authorization, update-offset persistence and
   typed command parsing.
6. Implement one-time migration approval buttons and reply-bound textual
   confirmation.
7. Add safe status/details rendering from structured events and bounded
   redacted excerpts.
8. Add Vuelta-side typed command/approval consumption without shell execution
   or transport knowledge.
9. Add tests for crashes, duplicate Telegram updates, duplicate callbacks,
   expired/mismatched approvals, unauthorized users, malformed input, Telegram
   outages, database contention and secret redaction.
10. Update configuration examples, README, project map and production runbook.

## Definition of done

- [x] Scan, update, deploy and rollback contain no direct Telegram API calls.
- [x] Vuelta atomically records operation events and outbox rows in SQLite.
- [x] The separate bridge sends and edits Telegram messages from committed
      outbox rows.
- [x] Telegram delivery failure cannot fail or repeat a Vuelta operation.
- [x] Incoming commands create only closed typed queue records.
- [x] The bridge has no Docker, GitHub, GHCR or project-checkout access.
- [x] Only the exact configured private chat and user can request
      state-changing actions.
- [x] Migration approval is one-time, expires and is bound to the exact
      project, commit, image digest and migration set.
- [x] Ambiguous free-form text cannot approve a release.
- [x] Duplicate updates, callbacks and retries cannot duplicate commands or
      approvals.
- [x] Telegram shows concise progress, success, failure and approval messages
      without unlimited raw logs.
- [x] `/details` returns only bounded redacted information.
- [x] Bot tokens and production secrets never enter SQLite or logs.
- [x] Docker test, race and lint checks pass.

## Out of scope

- Telegram API code inside Vuelta core.
- Arbitrary shell commands from chat.
- A public Telegram webhook.
- Multiple operators, roles or group-chat approval.
- Full raw logs in SQLite or Telegram.
- Editing source code or migrations from Telegram.
- LLM-generated operational commands.
- Telegram as the source of truth for operation state.

## Dependencies

1. Implement the SQLite schema and operation/outbox primitives in the update
   workflow task.
2. Add deploy approval records and typed command consumption in the deployment
   task.
3. Enable the bridge first in notification-only mode.
4. Enable read-only `/status` and `/details`.
5. Enable update/deploy commands.
6. Enable migration approvals only after rejection, expiry and rollback drills
   pass.

[Short summary](../short/30-07-26-app-sqlite-telegram-bridge.md)
