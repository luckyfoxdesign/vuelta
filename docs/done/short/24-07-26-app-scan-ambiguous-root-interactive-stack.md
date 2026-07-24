# Scan: Interactive Stack Selection On Ambiguous Root

**Commits:**
- app `81d0560` — "fix: prompt for missing value on ambiguous scan onboarding"

## What Changed

`vuelta scan` on a project root matching multiple stacks (for example `Dockerfile`+`compose.yml` alongside `requirements.txt`) used to fail closed and write nothing, even on an interactive TTY. It now reuses the prompt loop already used by `project add`: on an interactive terminal it asks for the missing stack (and any other ambiguous value — package manager, verification, branch, remote) and continues onboarding; `--no-input` and `--json` keep failing closed with no prompt and no write.

The prompt/resolve loop was extracted into a shared `resolveAmbiguousWorkspace` helper used by both `scan`'s project-local onboarding and `project add`, removing the previous duplicated loop.

`docs/runbook-local.md` documents the new interactive-vs-non-interactive behavior.

[Full plan](../long/24-07-26-app-scan-ambiguous-root-interactive-stack.md)
