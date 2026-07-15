**Commits:**
- app `615d12e` — "feat: add CLI parser and help foundation"

---
type: task
status: done
project: app
created: 2026-07-15
area:
  - cli
  - ux
related_code:
  - app/cmd/vuelta/cli.go
  - app/cmd/vuelta/cli_test.go
  - app/cmd/vuelta/main.go
  - app/cmd/vuelta/main_test.go
related_docs:
  - docs/ideas/app-cli-ux-redesign.md
---

# CLI UX redesign A — parser and help foundation

**Status:** done
**Last checked:** 2026-07-15

## Goal

Create the shared parser, global-option, help, and output foundations required
by the CLI redesign without changing pipeline or other `internal/*` behavior.

## Context

This is the first task in the ordered CLI redesign. The current entrypoint uses
stdlib `flag`, which stops at the first positional argument and leaks ordering
constraints into the interface. Help is also assembled as one broad usage
surface instead of command-specific, testable output.

The source contract is `docs/ideas/app-cli-ux-redesign.md`. Later tasks add the
new project, scan, and update behavior. This task must leave every currently
supported command functional and must not advertise commands that do not work
yet.

## Dependencies

None. Tasks B–E depend on this task in order.

## Stable State After Merge

- Legacy commands still execute with their existing semantics.
- Help lists only commands that are executable in this intermediate version.
- New parser and output primitives are ready for additive use by later tasks.
- No `internal/*` business logic changes.

## Implementation Steps

1. Introduce a common command router/parser that supports flags before and
   after positional arguments and recognizes `--` as the flag terminator.
2. Add global `-c`/`--config`, `--no-input`, `--no-color`, `-h`/`--help`, and
   `--version`, accepting global options before or after the subcommand where
   unambiguous.
3. Make `-h` and `--help` equivalent and ensure help exits successfully without
   executing the requested command.
4. Add command-specific help definitions, concise top-level help, audience
   grouping, examples-first layout, and typo suggestions that never execute a
   guessed command.
5. Add shared stdout/stderr and TTY formatting primitives: no animation or ANSI
   on redirected output, `NO_COLOR`, `TERM=dumb`, and `--no-color` support.
6. Add golden tests for top-level help, command help, parse errors, version,
   global option placement, interspersed flags, `--`, and non-TTY formatting.
7. Keep command definitions centralized so later tasks can extend help without
   duplicating usage strings.

## Definition Of Done

- [x] Both `vuelta update --dry-run ID` and
  `vuelta update ID --dry-run` can be represented by the parser, even before
  the new update behavior is enabled.
- [x] Global options work before and after subcommands where unambiguous.
- [x] `-h` and `--help` are equivalent for top-level and nested commands.
- [x] Help never advertises a command that is not executable in this merge.
- [x] Unknown commands return an actionable suggestion without auto-correction.
- [x] Redirected output contains no color or interactive animation.
- [x] Existing commands retain their behavior.
- [x] `cmd/vuelta` tests cover the public parsing and help contract.
- [x] `docker compose run --rm test`, `race`, and `lint` pass.

## Out Of Scope

- New `project`, unified `scan`, or new `update` behavior.
- Snapshot format changes.
- Removal of `run` or legacy `package ...` commands.
- Changes to pipeline, sandbox, updater, scanner, or deploy units.

## Related

- Source contract: `docs/ideas/app-cli-ux-redesign.md`
- Next task: `docs/backlog/todo/15-07-26-app-cli-ux-redesign-b-project-config.md`

[Short summary](../short/15-07-26-app-cli-ux-redesign-a-parser.md)
