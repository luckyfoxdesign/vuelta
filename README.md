> **Archived 2026-12-08.** This workspace moved into
> [luckyfoxdesign/maintenance-worker-workspace](https://github.com/luckyfoxdesign/maintenance-worker-workspace):
> docs and tasks live in its `docs/` (project `vuelta`, files `*-vuelta-*`, architecture in
> `docs/product/architecture/vuelta/`), and the CLI code
> [luckyfoxdesign/vuelta-cli](https://github.com/luckyfoxdesign/vuelta-cli) is checked out there as `vuelta/`.
> This repo is read-only history.

# Vuelta Workspace

This repo stores shared LLM context, task docs, and product docs for `vuelta` — a CLI for vulnerability scanning and conservative repair of dependencies and referenced Docker images. Scheduling, project tests, Git operations and deployment belong to the consumer.

Code repos live as independent git repos inside this workspace:

```text
dev/vuelta/
├── app/          # vulnerability scan/fix CLI
├── landing/       # landing page at vuelta.luckyfox.design
└── docs/
```

Production routing/TLS for `vuelta.luckyfox.design` is handled by the external `dev/traefik-apps` project, not by a repo in this workspace.

This workspace repo is not deployed. It exists to organize context, tasks, docs, and repeatable agent workflows.

## Start Here

After cloning:

1. Root docs already use the `vuelta` name; update them if the project is renamed again.
2. Run:

```bash
bash scripts/init-workspace.sh
```

3. For each code repo, create or clone it under the workspace.
4. Copy the repo template into each code repo:

```bash
cp -r _templates/sub-repo/. app/
```

5. Fill each repo's `AGENTS.md`, `CLAUDE.md`, `PROJECT_MAP.md`, and `scripts/update-project-map.sh`.
6. Keep workspace `PROJECT_MAP.md` as an aggregator only. Repo internals belong in `<repo>/PROJECT_MAP.md`.

## Files To Read

For humans:

- `README.md` — entrypoint and setup.
- `docs/folder-rules.md` — docs, backlog, done, and project-map rules.
- `PROJECT_MAP.md` — current workspace map.

For coding agents:

- `AGENTS.md` — required behavior, permissions, `/start-task`, `/complete-task`.
- `CLAUDE.md` — compact workspace context.
- `<repo>/AGENTS.md` and `<repo>/CLAUDE.md` — repo-local rules.
- `<repo>/PROJECT_MAP.md` — repo-local structure map.

## Task Flow

Tasks live in workspace `docs/`, not inside code repos.

```text
docs/backlog/todo/  ->  docs/wip/  ->  docs/done/long/
                                      ->  docs/done/short/
```

Use:

- `/start-task` to move a task into WIP, read context, and plan.
- `/complete-task` to write done docs, collect commits, and close the task.

The full algorithms are in `AGENTS.md`.

## Project Maps

Project maps prevent agents from scanning the whole repo.

- Root `PROJECT_MAP.md` aggregates workspace-level facts.
- `<repo>/PROJECT_MAP.md` describes one code repo.
- `generated` blocks may be rewritten by scripts.
- `manual` blocks are protected.
- Map scripts are project-specific:
  - `scripts/update-project-map.sh`
  - `<repo>/scripts/update-project-map.sh`

## Workspace Scripts

Host-side helpers in `scripts/` (run on the host, not in Docker). All are warning-only:

- `init-workspace.sh` — create the docs folder structure (run once after cloning).
- `build-done-index.py` — regenerate `docs/done/INDEX.md` from done summaries.
- `validate-docs-frontmatter.py` — report docs files with missing/invalid frontmatter.
- `build-code-index.py` — build `docs/code-index.md` from `related_code` frontmatter.
- `check-context-budget.sh` — warn when hot-context files exceed their budgets.
- `check-no-flow-duplication.sh` — keep the task-flow algorithm only in `AGENTS.md`.

## Safety Defaults

- Do not read `.env`, `.env.*`, or private key material (`.ssh/`, `*.pem`, `*.key`).
- `.env.example` may be read and edited.
- Code work is Docker-only.
- Do not run destructive commands unless explicitly requested.
- Never commit or log secrets.
- On the server: inspect before modifying; firewall, sshd, TLS, and server `.env` are off-limits unless the task explicitly asks.
- Before deploy: pre-deploy checks in `docs/runbook-prod.md` (tests, lint, prod build, diff review).

See `AGENTS.md` → Security for the exact policy.
