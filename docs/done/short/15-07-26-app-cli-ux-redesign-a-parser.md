# CLI parser and help foundation

**Commits:**
- app `615d12e` — "feat: add CLI parser and help foundation"

## What Changed

- Added a centralized command catalog and parser with interspersed flags, `--`, global config/input/color/help options, and version output.
- Added examples-first command help, audience grouping, successful help exits, and actionable typo suggestions without automatic execution.
- Added shared terminal-output policy for redirected output, `NO_COLOR`, `TERM=dumb`, and `--no-color`, plus golden and behavioral CLI tests.
- Preserved all executable legacy commands, including `run` and `package ...`, for this intermediate redesign phase.

[Full plan](../long/15-07-26-app-cli-ux-redesign-a-parser.md)
