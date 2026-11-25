---
type: architecture
status: done
project: app
created: 2026-07-30
area:
  - updates
  - sqlite
  - github-actions
  - history
  - resources
source:
  kind: task
---

# Resource-conscious update workflow

> Superseded by [vulnerability focus](vulnerability-focus.md), SM-04.13,
> 2026-11-25. The following describes the historical update/SQLite/GitHub
> orchestration, removed from active Vuelta. Scheduling, Git operations,
> notifications and deployment belong to the consumer. Historical source is
> recoverable from `pre-vuln-focus`; deployment reference is in `app/attic/`.

## Decision

Vuelta's normal production update path is a read-only server scan followed by
an exact GitHub Actions dispatch. Dependency mutation, lock resolution,
security verification, repository tests, branch creation, and pull-request
creation run on a GitHub-hosted runner.

The production server never installs project dependencies, resolves lock
files, runs project tests, builds images, or hosts a GitHub runner during an
ordinary update.

## Durable state

One machine-owned pure-Go SQLite database is the durable source for:

- configured project identity and scan runs;
- current dependency state and actual resolved-version transitions;
- GitHub update jobs;
- operations and typed operation events;
- transport-neutral notification outbox intents;
- approval requests and closed operator commands.

Schema changes use explicit migrations and `PRAGMA user_version`. Opening a
newer or corrupt database fails closed; it is never silently recreated.
The database directory and SQLite files are private, writes use one bounded
connection plus a busy timeout, and all timestamps are UTC.

An operation event and its optional outbox intent share one transaction.
Outbox rows contain only an event type and bounded redacted summary. Tokens,
environment values, project contents, diffs, command output, raw logs,
Telegram identifiers, and transport templates are forbidden.

Repeated identical scans upsert `last_seen_at`. A dependency version event is
inserted only when the resolved/installed version changes.

## Candidate policy

The machine safety floor is 14 days. Project policy and CLI input cannot
silently shorten it.

Routine candidates must be:

- direct dependencies with proven ownership;
- stable and not yanked;
- patch or minor changes;
- eligible under authoritative publication time, durable first observation,
  or a scanner that proved the full cooldown.

Major changes remain deferred unless explicitly requested. Transitive,
unknown-version, prerelease, and yanked candidates cannot enter a routine
request. Adapters that cannot prove ownership report `unknown`, which is
fail-closed.

## Dispatch boundary

Each workspace allowlists one `owner/repository` and one workflow filename.
Machine config allowlists the GitHub API origin and token environment-variable
name. The token value never enters config, SQLite, command output, or a
container.

Dispatch inputs are versioned and closed:

```text
request_id
base_commit
policy_version=1
cooldown_days=14
include_major=true|false
```

The dispatch ref is the configured protected branch, while `base_commit` is
the exact successful-scan commit. The GitHub run is correlated by the opaque
request-specific run name and exact head SHA. Redirects, cross-origin
pagination, arbitrary workflow paths, shell fragments, and unbounded
responses are rejected.

Only already-known unfinished run IDs are synchronized. A transient GitHub
failure leaves durable state stale without repeating a dispatch.

## GitHub workflow

The managed repository owns a small `vuelta-update.yml` wrapper pinned to one
reviewed Vuelta commit. It calls the reusable workflow from the same commit.
GitHub concurrency allows only one update run per repository.

The reusable workflow:

1. validates the closed inputs;
2. checks out the exact base commit;
3. checks out and builds the pinned Vuelta engine;
4. rediscovers candidates under the same 14-day policy;
5. applies only the routine set in one package-manager resolution;
6. runs changed-path, security, and repository verification gates;
7. creates a branch and pull request only after success.

Its permissions are limited to repository contents and pull requests. It has
no production SSH, GHCR deployment, Docker-host, Telegram, or application
credentials, and cannot deploy.

## Separation from adjacent tasks

The blue-green deployment task reuses the SQLite operations/outbox foundation
but owns release images, Docker slots, Traefik switching, health checks,
migration approvals, and rollback.

The Telegram bridge task owns Telegram credentials, delivery leases, message
IDs, update offsets, retry policy, and authenticated UI. Vuelta core never
calls Telegram/webhook APIs and never allows an external interface to write
operation results or executable command text.
