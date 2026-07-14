**Commits:**
- app `8436ba9` — "feat: add configuration init wizard"

---
type: task
status: done
project: app
created: 2026-07-14
area:
  - cli
  - configuration
related_code:
  - app/cmd/vuelta/main.go
  - app/internal/config/config.go
  - app/internal/scanner/scanner.go
  - app/config.example.yaml
related_docs:
  - docs/runbook-local.md
source:
  kind: discussion
---

# Add a deterministic configuration-init wizard

**Status:** done
**Last checked:** 2026-07-14

## Goal

Let a new user create a valid Vuelta configuration without manually editing
YAML or relying on a local LLM. The CLI should inspect only a user-selected
project directory, offer detected configuration choices, and safely write a
validated config file.

## Context

`vuelta scan` presently requires a complete, validated config. This is
intentional: scanning and updating must be restricted to explicitly configured
`workspaces`, with no implicit parent-directory discovery. The onboarding
friction is that `config.yaml` is currently assembled manually (or by an
external local LLM).

The first implementation must be deterministic. Do not invoke an LLM, add an
LLM dependency, or send project metadata to an external service.

## Implementation Steps

1. Add `vuelta config init [project-path] [config-path]` and document its
   interactive and non-interactive behavior in CLI help and the local runbook.
2. Inspect only the explicitly supplied project path; detect supported stacks,
   package managers, lock files, Compose files, and candidate test services
   from allowlisted project-local files.
3. Present detected alternatives interactively and ask for only ambiguous or
   required values, including the selected stack/package manager, test profile,
   branch/remote, and changed-path allowlist.
4. Generate a minimal config from safe defaults and detected values. Never
   populate credentials, read `.env` files, discover ancestor projects, or
   weaken existing validation requirements.
5. Validate the generated config before writing. Create parent directories as
   needed, refuse to overwrite a config without an explicit `--force`, and
   save the file with owner-only `0600` permissions.
6. Provide flags for all required prompts so the command can run
   non-interactively in scripts; fail clearly when information is missing or
   detection is ambiguous.
7. Add unit tests for detection, prompting/flag validation, no-overwrite and
   permissions behavior, and rejection of paths outside the selected project.

## Definition Of Done

- [x] `vuelta config init` can create a valid config for a supported selected
  project without an LLM.
- [x] The wizard offers detected options and does not scan outside the supplied
  project path.
- [x] A generated config passes `vuelta config validate` before it is written.
- [x] Existing configs are not overwritten unless `--force` is given, and new
  configs have mode `0600`.
- [x] All unattended inputs have documented command-line flags.
- [x] Docker-based app tests and lint pass.

## Related

- Local usage: `docs/runbook-local.md`
- Example schema: `app/config.example.yaml`

[Short summary](../short/14-07-26-app-config-init-wizard.md)
