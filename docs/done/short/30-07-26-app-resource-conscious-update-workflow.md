# Resource-conscious Update Workflow With GitHub Actions

**Commits:**
- app `649a725` — "feat: add resource-conscious update workflow"

## What Changed

- Added a restrictive machine-owned SQLite history store for scan runs,
  dependency state, version events, operations, notification intents, approval
  requests, operator commands, and GitHub update jobs.
- Added delayed-latest policy selection for eligible direct stable
  dependencies, with a 14-day minimum cooldown and explicit major deferral.
- Changed `vuelta update PROJECT` into a confirmed GitHub Actions dispatch that
  records and synchronizes known workflow runs without mutating the server
  checkout.
- Retained local mutation only under the explicit `vuelta update local`
  compatibility command.
- Added a pinned reusable GitHub-hosted update workflow and managed-repository
  example that revalidates candidates, runs security and repository checks,
  and creates a pull request without deployment credentials or steps.
- Updated scan persistence, status/history output, configuration, CLI help,
  README, project map, and architecture documentation.
- Passed Docker tests, race detection, and golangci-lint.

[Full plan](../long/30-07-26-app-resource-conscious-update-workflow.md)
