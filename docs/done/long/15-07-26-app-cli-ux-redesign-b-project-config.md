**Commits:**
- app `3de7bab` — "feat: redesign project config commands"

---
type: task
status: done
project: app
created: 2026-07-15
area:
  - cli
  - configuration
  - ux
related_code:
  - app/cmd/vuelta/main.go
  - app/cmd/vuelta/main_test.go
  - app/internal/config/config.go
  - app/internal/configinit/init.go
  - app/internal/configinit/init_test.go
  - app/config.example.yaml
related_docs:
  - docs/ideas/app-cli-ux-redesign.md
  - docs/done/long/14-07-26-app-config-init-wizard.md
---

# CLI UX redesign B — project and config commands

**Status:** done
**Last checked:** 2026-07-16

## Goal

Separate config-file creation from project onboarding by introducing
`project list` and `project add`, while preserving and reusing the safe
detection, prompting, validation, and path-confinement work already implemented
for the config-init wizard.

## Context

Depends on task A. App commit `8436ba9` added a deterministic
`config init` wizard that detects project settings, supports interactive and
flag-driven use, validates output, confines reads to the selected path, and
writes a protected config. This redesign does not discard that work.

The responsibilities change:

- `config init` creates an empty config container;
- `project add PATH` detects, validates, and appends one workspace;
- `project list` exposes stable names and paths.

The merge must produce a complete, usable onboarding flow:

```text
vuelta config init
vuelta project add . --name api
vuelta scan
```

## Dependencies

- `15-07-26-app-cli-ux-redesign-a-parser.md`

## Stable State After Merge

- The new config/project commands are fully usable and documented in help.
- Legacy scan, update, and run commands remain available.
- Existing configs without project names still load without automatic rewrite.
- No scan, snapshot, update, pipeline, or deploy behavior changes.

## Implementation Steps

1. Add persistent, unique `name` to `config.Workspace`; validate duplicate
   names and canonical paths.
2. Implement lazy migration for configs without `name`: use basename at
   runtime with a warning, but do not rewrite on load.
3. Change `config init` to create an empty protected config at the default or
   global `--config` path. Refuse an existing file unless `--replace` is
   explicit; require confirmation or `--yes` for replacement.
4. Remove destructive `--force` semantics from the new interface.
5. Implement `project list [--json]` with stable name and canonical path.
6. Implement `project add [options] [--yes] PATH`, reusing detection, prompt,
   non-interactive flags, validation, and path confinement from app commit
   `8436ba9`.
7. Make identical repeated additions idempotent; reject conflicting name,
   path, or settings without writing.
8. Edit only `workspaces[]` through `yaml.Node`, preserving comments and key
   order. Show a diff before mutation and write atomically with existing
   `0600`, regular-file, and no-symlink guarantees.
9. Allow `project add` on an existing unnamed path to persist an explicit name
   after showing the diff.
10. Add the common versioned JSON envelope to `project list` and
    `config validate`; ensure `--json` changes representation only.
11. Update `config.example.yaml`, command help, and project map entries affected
    by the new command surface.

## Definition Of Done

- [x] `config init` creates an empty valid config and never adds a workspace.
- [x] Replacement requires both explicit `--replace` and confirmation or
  `--yes`; `--force` is not part of the new interface.
- [x] `project add` retains all security and deterministic detection guarantees
  from app commit `8436ba9`.
- [x] `project add` preserves YAML comments and unrelated key ordering.
- [x] Writes are atomic, reject symlinks, and do not weaken `0600` permissions.
- [x] Project names and canonical paths are unique and stable.
- [x] Existing unnamed configs load lazily without rewrite.
- [x] `project list --json` and `config validate --json` emit valid envelopes
  on success and failure.
- [x] Tests cover interactive, `--no-input`, `--yes`, idempotency, conflicts,
  migration, diff, permissions, and atomic-write failures.
- [x] `docker compose run --rm test`, `race`, and `lint` pass.

## Out Of Scope

- Unified scan and target resolution.
- Snapshot format changes.
- New update behavior.
- Removal of legacy commands or deploy migration.

## Related

- Source contract: `docs/ideas/app-cli-ux-redesign.md`
- Reused implementation: app `8436ba9`, workspace completion `6042b34`
- Previous task: `docs/backlog/todo/15-07-26-app-cli-ux-redesign-a-parser.md`
- Next task: `docs/backlog/todo/15-07-26-app-cli-ux-redesign-c-scan-snapshots.md`

[Short summary](../short/15-07-26-app-cli-ux-redesign-b-project-config.md)
