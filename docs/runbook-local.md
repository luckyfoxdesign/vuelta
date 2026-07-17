# Local Vuelta Runbook

This is the reproducible local path for Vuelta. The workspace repository is
documentation only and is never deployed. Routing and TLS for
`vuelta.luckyfox.design` belong to the separate `dev/traefik-apps` project.

## Host prerequisites

- `git`, Docker Engine/Desktop, and Docker Compose v2;
- Docker access for the containerized Trivy/OSV-Scanner CVE gate;
- `crane` or Docker's `docker manifest inspect` for deliberate digest refreshes;
- Go 1.26 only when building binaries; all tests, linting, dependency work,
  and cross-compilation run through Docker.

Start from the workspace root. Do not run Poetry, uv, pip-tools, npm, pnpm,
or Bun on the host.

```bash
cd app
docker compose run --rm test
docker compose run --rm race
docker compose run --rm lint
make build
```

`make build` writes `vuelta` and `vuelta-scheduler` binaries for darwin/arm64
and linux/amd64 under `app/bin/`.

## Local egress policy

Package-manager code has network access only through the checked-in local
forward proxy. Its update network is Docker-internal, so an updater cannot
fall back to Docker's default bridge. Start the proxy before a real update:

```bash
cd app
docker compose up -d egress-proxy
docker compose ps egress-proxy
```

The allowlist lives in `app/egress/main.go` and includes PyPI, npm, Bun,
GitHub/GHCR, and the Docker registry endpoints used by the supported
updaters. Add a required registry deliberately to that list, rebuild the
proxy, and review the change before adding its workspace. The proxy must stay
on both the default network and `vuelta-update-egress`; update containers join
only the latter and get `HTTP(S)_PROXY` from Vuelta.

If the network or proxy container is missing, `vuelta update SNAPSHOT_ID`
returns an environment failure before launching an update container. There is
no local bypass for a registered workspace. Stop the proxy after manual work
if desired:

```bash
docker compose stop egress-proxy
```

## Configuration and fixtures

Create an empty protected config, then add each project explicitly. Project
detection inspects only the named directory and supported project-root
manifests, lock files, Dockerfiles, and Compose files. It does not inspect
parent directories, `.env` files, credentials, or send project metadata to a
service. Config writes are atomic and preserve comments and safe permissions.

```bash
app/bin/vuelta-darwin-arm64 config init --no-input \
  --config ~/.config/vuelta/config.yaml
app/bin/vuelta-darwin-arm64 project add /absolute/path/to/project \
  --name api-service --yes --no-input \
  --config ~/.config/vuelta/config.yaml
```

Verification detection reads only declarative root-level Compose and package
metadata; it never executes project code. It proposes bounded `test`, `lint`,
`typecheck`, `check`, and `build` candidates only. Dev, start, preview, watch,
interactive, shell-string, and inherited scalar Compose commands are not
verification candidates. With no reliable candidate, the project is
registered as `scan_only`: scans remain read-only, while `update` and
`update --dry-run` fail closed before sandbox creation.

When detection finds more than one supported stack, package manager, or
verification candidate, select values explicitly. Repeat `--verification` for
a multi-step profile, or pass `--scan-only` deliberately. Existing configs are
never overwritten by init; full replacement requires `config init --replace`
plus a reviewed confirmation. For scripts and CI, pass all values that cannot
be uniquely detected instead of relying on prompts:

```bash
app/bin/vuelta-darwin-arm64 project add /absolute/path/to/project \
  --name api-service --no-input --yes \
  --stack node --package-manager pnpm \
  --verification test-compose-test \
  --verification build-compose-build \
  --branch main --remote origin \
  --allow-path package.json --allow-path pnpm-lock.yaml \
  --config ~/.config/vuelta/config.yaml
```

For a Docker stack, additionally pass `--docker-file` and `--runtime-image`
when they cannot be uniquely detected. Each runtime image must be an immutable
`@sha256:` reference. The wizard rejects Compose, Dockerfile, and allowlist
paths that escape the selected project. Before saving a ready profile it also
checks that every selected service exists and passes the strict Compose
policy. Each step stores explicit argv, a positive timeout, required/optional
status, and explicit success exit codes. It uses safe defaults for the pinned
scanner/update images and egress policy; no notification destination or token
is populated.

Never put a GitHub token directly in YAML: `token_env: GITHUB_TOKEN` names an
optional environment variable, which is consumed only by the read-only GitHub
client and is never passed into update/test containers. If you prefer to edit
a template, `app/config.example.yaml` remains available.

Set `vuln_scan.dependency_source` to exactly one of `trivy`, `osv-scanner`, or
`github-dependabot`; it replaces the former `vuln_scan.tool` and
`github_advisories.enabled` switches. Image scans remain independent of that
choice and use Trivy for OS packages only. For a private GitHub remote with
`github-dependabot` selected, use a fine-grained token with only
**Dependabot alerts: read** and export it in the shell that runs Vuelta; do
not echo it or place it in a file. Use the fixture setup from
`internal/testfixture` to create fresh temporary Git repositories from
`app/testdata/fixtures/projects/`; fixtures are deliberately not stored with
nested `.git` directories.

`testdata/fixtures/mock-claude/claude` is the `claude_bin` stand-in for the
autofix tests. The Go fixture helpers start deterministic mock registry,
GitHub-alert, and deploy-target boundaries; they do not contact public
services. For a manual integration run, point the test configuration at those
mock endpoints and retain the strict proxy for the actual package registries.

Validate the configuration before any update:

```bash
app/bin/vuelta-darwin-arm64 config validate \
  --config ~/.config/vuelta/config.yaml
app/bin/vuelta-darwin-arm64 scan --project api-service \
  --config ~/.config/vuelta/config.yaml
app/bin/vuelta-darwin-arm64 update --dry-run SNAPSHOT_ID \
  --config ~/.config/vuelta/config.yaml
```

`config validate`, scan output, and update confirmation print the verification
plan. Snapshot format 4 binds the update to the exact profile identity;
changing a command, timeout, success code, service, or step requires a new
scan.

Use the Linux binary on Linux. `scan` is read-only. `update --dry-run` still
creates and removes a sandbox, but never commits, pushes, or creates a deploy
candidate. A durable update requires an interactive confirmation or `--yes`.

To exercise the external automation path, use deterministic fixtures or a
reviewed non-production config:

```bash
app/bin/vuelta-scheduler-darwin-arm64 \
  --vuelta app/bin/vuelta-darwin-arm64 \
  --config ~/.config/vuelta/config.yaml \
  --failure-policy continue --findings-policy report
```

The scheduler emits one aggregate JSON document on stdout and child plans and
diagnostics on stderr. It parses only versioned JSON envelopes, updates one
snapshot per process, and returns non-zero for aggregated scan/update failures.

## Refreshing image pins

`config.example.yaml` contains real arm64 manifest digests obtained on
2026-07-14. Refresh them only during an explicit image/toolchain update:

```bash
docker manifest inspect --verbose python:3.12-slim
docker manifest inspect --verbose ghcr.io/astral-sh/uv:0.6.14
docker manifest inspect --verbose node:22
```

Record the chosen platform digest in the config, retain the human-readable
tag/version, run `vuelta config validate` with a fixture config, then execute
the Docker test/lint suite. Update the corresponding exact `poetry`,
`pip_tools`, or `npm_check_updates` version only after testing it in the
pinned update image. Never replace a digest with `latest` or a tag alone.

## Acceptance checklist

| Criterion | Local evidence |
|---|---|
| #1 | `py-poetry-ok`, `node-pnpm-ok`, `docker-app-ok` through the fixture pipeline. |
| #2, #8 | `py-poetry-failtest` plus `mock-claude` in fix and failure modes. |
| #3, #9 | `node-pnpm-cve` and its deterministic vulnerability report. |
| #4 | `vuelta config validate` with missing-path, non-Git, invalid-stack, and non-0600 fixture configs. |
| #5 | `make build`. |
| #6 | `docker compose run --rm test` (and `race` for concurrent coverage). |
| #7 | `README.md` and this runbook. |
| #10 | in-memory paginated `mock-github-alerts`, with and without its read-only token. |
| #11, #13 | malicious-postinstall, escape-symlink, and every `bad-compose-*` fixture. |
| #12 | deterministic mock registry/deploy target: signed immutable candidate, health/smoke failure, and rollback to the previous digest. |
| #14 | `docker-app-cve`: exact base-image and runtime-image digest findings, across the configured platform, block the update/deploy handoff. |

The complete deterministic suite is the first command in this runbook. Do
not point acceptance fixtures at a production repository, registry, deploy
target, or host credential store.
