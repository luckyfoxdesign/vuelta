# Project and config commands

**Commits:**
- app `3de7bab` — "feat: redesign project config commands"

## What Changed

- Split onboarding into an empty, protected `config init` and a deterministic `project add PATH` flow with reviewed diffs and explicit confirmation.
- Added persistent workspace names, canonical-path and name uniqueness, lazy warnings for unnamed legacy configs, and project-scoped changed-path allowlists.
- Added comment-preserving `yaml.Node` edits, idempotent additions, conflict rejection, atomic writes, permission preservation, and symlink protection.
- Added `project list --json` and `config validate --json` with the common versioned envelope on success and failure, plus updated help and examples.
- Verified the full Docker test suite, race detector, and lint checks.

[Full plan](../long/15-07-26-app-cli-ux-redesign-b-project-config.md)
