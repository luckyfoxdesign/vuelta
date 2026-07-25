# Deterministic Stack Resolution For Human And Automation

**Commits:**
- app `a8a1ceb` — "feat: extract ecosystem adapters and add deterministic stack resolution"

## What Changed

`vuelta scan` now resolves ambiguous stack detection (e.g. a project with both `docker` and `python` signals) through one fixed order: explicit `--stack` flag (new, closes the companion bug where the old error named a flag `scan` didn't accept) > persisted `.vuelta.yaml` `workspace.stack` > interactive prompt (tty only, no `--no-input`/`--json`) > fail fast. The fail-fast error now names the exact next step instead of only listing detected options.

Every scan of an already-onboarded project re-detects stack signals and compares them to the persisted value: a mismatch warns non-fatally in an interactive session and fails closed (non-zero exit) under `--no-input`/CI, so a stale `workspace.stack` can no longer silently drive a scan against the wrong manifest. An explicit `--stack` that disagrees with the persisted value fails fast naming both ways to change it deliberately, rather than auto-rewriting the workspace.

Decision and resolution order are documented in `docs/product/architecture/stack-resolution.md`, including a known limitation discovered along the way (`configinit.IsTerminal` misclassifies `/dev/null` as a terminal) that was left as documented, not fixed, since correcting it needs a new dependency and touches every call site.

[Full plan](../long/25-07-26-app-stack-resolution-ux.md)
