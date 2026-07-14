# Аудит безопасности: пути CLI, касающиеся машины пользователя

**Commits:**
- app `9b0830c` — "fix: add regression test for tracked symlink sandbox escape"

## What Changed

- Adversarial review of every host-touching CLI path (`localupdate`, `sandbox`, `egress`, `updater`, `deployworker`, `autofix`, `config`, `updatesnapshot`) against its documented guarantees (C1–C20, all PASS). No exploitable vulnerability found today.
- Logged six hardening findings (H1–H6, none exploitable in the current configuration) and two correctness/availability notes (O1–O2) for future follow-up; no `docs/backlog/bugs/` entries were needed.
- Added `TestPrepareRejectsTrackedSymlinkArchiveMember` in `internal/sandbox/sandbox_test.go`, closing a test-coverage gap: the sandbox already rejected tracked symlink archive members, but only the untracked-symlink case had a regression test.

[Full plan](../long/14-07-26-app-cli-host-security-audit.md)
