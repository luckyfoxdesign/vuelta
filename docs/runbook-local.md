# Local Vuelta Runbook

This is the reproducible local path for Vuelta. The workspace repository is
documentation only and is never deployed. Routing and TLS for
`vuelta.luckyfox.design` belong to the separate `dev/traefik-apps` project.

## Host prerequisites

- `git`, Docker Engine/Desktop, and Docker Compose v2;
- Docker access for the containerized Trivy/OSV-Scanner CVE gate;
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

## Docker bootstrap and local egress policy

Trust one explicit local Unix socket after reviewing the displayed daemon
identity. Ambient Docker contexts, config, TLS, proxy variables, and credential
helpers are ignored:

```bash
app/bin/vuelta-darwin-arm64 environment bootstrap \
  --socket "$HOME/.docker/run/docker.sock" \
  --config "$HOME/.config/vuelta/config.yaml"
```

Package-manager code then gets network access only through the proxy runtime
embedded in that binary. Before the first networked stage, Vuelta builds and
validates the proxy by local `sha256` image ID, creates or verifies its labeled
internal network/container, waits for health, and reuses it across the command.
Invocation-created resources are removed on exit; set
`update.egress.persistent: true` only when reviewed resources should remain for
later commands. A source checkout and `docker compose up` are not part of the
installed CLI flow.

The allowlist implementation lives in `app/internal/egress/egress.go` and the
proxy in `app/internal/egressproxy/`. Foreign name collisions, stale identity,
unexpected attachments, or failed health return a stage-specific environment
failure. There is no unrestricted bridge fallback for scanner containers.

## Toolchain profiles and scanner images

Registered Node and Python workspaces use adaptive embedded defaults. Vuelta
reads only `package.json` plus the selected lock, or `pyproject.toml` plus the
selected lock, chooses Node 20/22/24 or a supported Python runtime, and builds
the matching embedded scanner Dockerfile locally on first use. The local image
ID is cached by a content hash of the Dockerfile, helper files, platform, and
build arguments; later scans reuse it without rebuilding.

`update.toolchain_profiles` is optional and contains only operator-reviewed
exceptions. A compatible override wins over the default; `config validate`
prints `source=override` or `source=default`. Unsupported constraints and
failed local builds are per-workspace warnings in scan summary and `--json`;
other workspaces continue and the command returns the partial-result exit code.
The supported update managers are npm, pnpm, Poetry, uv, and pip-tools.
`python/requirements` is a distinct scan-only profile for a root
`requirements.txt` with no `requirements.in`; it returns exact-pin candidates
but has no mutation contract or snapshot. `node/bun`
produces an actionable unsupported-toolchain warning before Docker:
`npm-check-updates` cannot use the mandatory proxy under Bun, and native
`bun outdated` has no stable structured output contract.
Use `workspaces[].toolchain_profile` only to select a reviewed exact override;
it does not bypass runtime, manager, lock, platform, or capability checks.
Snapshot format 7 records the exact target root plus the selected source,
exact local image identity, runtime, package-manager, scanner versions,
platform, user, and capabilities.
Update-side drift enforcement for adaptive defaults is phase 2.

Python runtime support is a reviewed embedded catalog, not a live lifecycle
lookup. The same catalog drives Poetry, uv, pip-tools, requirements scanning,
diagnostics, and test matrices:

<!-- generated:python-runtime-policy:start -->
| CPython family | Reviewed lifecycle | Scheduled upstream EOL |
|---|---|---|
| 3.10 | security | 2026-10 |
| 3.11 | security | 2027-10 |
| 3.12 | security | 2028-10 |
| 3.13 | bugfix | 2029-10 |
| 3.14 | bugfix | 2030-10 |

The no-constraint fallback is **Python 3.12**. Scanner base images use `python:<family>-slim-bookworm`.
<!-- generated:python-runtime-policy:end -->

Do not change the fallback just because a newer family exists. Before adding
or removing a family, verify the pinned Poetry, uv, pip, pip-tools, and helper
versions on `linux/amd64` and `linux/arm64`, then review lifecycle evidence.
Python 3.10 must be reviewed for removal by its scheduled October 2026 EOL.
Run `python3 scripts/sync-python-runtime-policy.py` to check documentation
drift, or add `--write` after an intentional policy change.

Supported pairs and their detection, exact scan inputs, constraints, scanner
argv/decoder, optional mutation contract, and intended changed paths come from
the explicit built-in catalog in `app/internal/ecosystems/catalog`. Concrete
implementations live under `app/internal/ecosystems`; core execution and
security policy remain outside adapters. New snapshots also bind the adapter
ID/version. Legacy format-7 snapshots without those two fields remain valid
only through their existing TTL.

Build inputs live under `app/scanner-images/` and are embedded in the binary.
Live scans invoke `ncu`, `pnpm`, Poetry, uv, or the versioned
`vuelta-pip-tools-scan` helper directly.
The shared Python helper reads direct exact `requirements.in` pins for
pip-tools or the reviewed root `requirements.txt` for the scan-only profile,
then queries bounded PyPI JSON metadata. It reports unsupported records by
line, does not follow `-r`/`-c`, and does not inspect packages installed in the
scanner image. Runtime `npx`, `bunx`, Corepack downloads, project dependency
installation, and runtime `pip install` are not used by profile-based scans or
updates.

## Real-engine acceptance matrix

The real-engine suite is deliberately excluded from deterministic unit tests.
It is manual/networked (or scheduled), uses the production binary, locally
built adaptive scanner images, the real internal egress proxy/network, and
bounded 12-minute case timeouts. It categorizes failures as `infrastructure`,
`compatibility`, `scanner`, `parsing`, or `security`.

Create a reviewed matrix from `app/acceptance/matrix.example.yaml`. Include one
case for every supported runtime, package manager, lock format, and platform.
The checked-in example must cover the oldest and newest catalog runtime for
Poetry, uv, pip-tools, and requirements; its unit contract fails when those
boundary profiles drift.
The fixture must contain at least one outdated dependency so scan creates a
snapshot. Set `min_release_age_days` to a positive value only when that exact
tool version implements the gate; otherwise use zero and keep the profile
capability false. Do not place credentials or private registry configuration
in the matrix or fixture.

On Docker Desktop macOS, point the harness at the approved Desktop socket if
the default path is unavailable:

```bash
cd app
export VUELTA_DOCKER_SOCKET=/absolute/approved/docker.sock
scripts/real-engine-acceptance.sh /absolute/path/to/matrix.yaml
```

On Linux Docker Engine the default `/var/run/docker.sock` normally applies:

```bash
cd app
scripts/real-engine-acceptance.sh /absolute/path/to/matrix.yaml
```

The harness creates temporary Git fixtures on a path mounted identically into
the test container and host daemon, starts only the checked-in egress proxy,
and runs `config validate → project onboarding → scan --only packages →
project-local snapshot load → targeted update --dry-run`. It verifies the
profile/input identity, clean live worktree, an
ignored secret-like sentinel, and scanner/sandbox cleanup. It never reads
developer registry or cloud credentials; image pulls must be public or
pre-provisioned through the isolated Docker configuration.

The verified Docker Desktop macOS arm64 baseline includes `node/pnpm`,
`node/npm`, and `python/poetry`/`python/uv`. Add `python/pip-tools` and
`python/requirements` with a released image containing
`vuelta-pip-tools-scan` version 1.1.1. The requirements case must assert
scan-only candidates, no snapshot, a clean worktree, and the machine-readable
`manifest_has_no_safe_mutation_contract` reason. Keep
`node/bun` out of the matrix until Bun offers a proxy-compatible scanner with
a stable structured output contract; Vuelta rejects it before Docker instead
of allowing a generic scanner failure.

When adding an adapter, update the explicit catalog and shared contract test,
then add malformed/oversized/symlink fixtures and a real-engine case covering
the exact scanner/update argv and unchanged hardening. See
`docs/product/architecture/ecosystem-adapters.md`.

## Configuration and fixtures

For normal project-local use, run:

```bash
cd /absolute/path/to/project
app/bin/vuelta-darwin-arm64 scan
```

If the root has one unambiguous supported profile, the first invocation
atomically creates `/absolute/path/to/project/.vuelta.yaml`, adds only
`/.vuelta/` to the root `.gitignore`, and immediately continues the scan.
Review and commit those versioned files; the first snapshot is deliberately
deferred until a clean repeated scan. Later scans reuse onboarding without
rewriting it. Project
detection checks only allowlisted root-level markers and does not require
`.git`; filesystem, home, temp, system, config/cache, credential, and symlink
roots fail before any write. An ambiguous root (more than one detected stack,
package manager, or other required selection) prompts for the missing value
on an interactive TTY and otherwise fails before any write; `--no-input` and
`--json` always fail closed without prompting. `--directory PATH` selects the
exact canonical root. `--config PATH` disables auto-creation and uses only the
selected config.

`.vuelta.yaml` contains project policy only and keeps `workspace.path: .`.
Docker endpoint/daemon trust remains in the OS user config. Operational state
is private to the selected project:

```text
.vuelta/
├── last-scan.md
└── snapshots/<SNAPSHOT_ID>.json
```

The directory and files use 0700/0600 modes. Symlinks, special files,
permissive/foreign state, oversized reports/snapshots, and cross-project
snapshot copies fail closed.
Bootstrap machine trust once with an explicit socket:

```bash
app/bin/vuelta-darwin-arm64 environment bootstrap \
  --socket /absolute/path/to/docker.sock --yes \
  --config ~/.config/vuelta/config.yaml
```

Gitless scans return dependency/vulnerability results normally and expose the
machine-readable `git_repository_not_found` capability reason. Git-bound
snapshot/update stages remain disabled until Git metadata exists.

Bootstrap creates the protected config when it does not exist. You may also
create an empty protected config first, then bootstrap Docker and add each
project explicitly. Project
detection inspects only the named directory and supported project-root
manifests, lock files, Dockerfiles, and Compose files. It does not inspect
parent directories, `.env` files, credentials, or send project metadata to a
service. Config writes are atomic and preserve comments and safe permissions.

```bash
app/bin/vuelta-darwin-arm64 config init --no-input \
  --config ~/.config/vuelta/config.yaml
app/bin/vuelta-darwin-arm64 --no-input environment bootstrap \
  --socket /absolute/path/to/docker.sock --yes \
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
plus a reviewed confirmation. A recognized legacy machine config with no
`schema_version` is different: interactive commands offer the narrow
`config migrate` operation, which preserves compatible settings, names any
retired fields it must remove, and atomically adds the current schema marker.
Ambiguous conversions fail closed. Automation must confirm that exact migration with
`vuelta --no-input config migrate --yes`; explicit unsupported versions are
never rewritten. For scripts and CI, pass all values that cannot be uniquely
detected instead of relying on prompts:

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
app/bin/vuelta-darwin-arm64 update --directory /absolute/path/to/project \
  --snapshot SNAPSHOT_ID --dry-run \
  --config ~/.config/vuelta/config.yaml
```

`config validate`, scan output, and update confirmation print the verification
and toolchain plans. Snapshot format 7 binds the update to the exact target,
verification and toolchain profile identities; changing a command, timeout,
success code, service, runtime, tool, image, platform, capability, or step
requires a new scan.

Use the Linux binary on Linux. After explicit onboarding, `scan` does not
mutate manifests, locks, or source; it only atomically refreshes ignored
`last-scan.md`, writes ready snapshots, and safely cleans expired recognized
snapshots. `update` resolves exact cwd or `--directory` before opening state.
Without `--snapshot` it selects the newest plan in that target only; an
invalid/stale/expired newest plan never falls back to an older one.
`update --dry-run` still creates and removes a sandbox, but never commits,
pushes, or creates a deploy candidate. A durable update requires an
interactive confirmation or `--yes`.

To exercise the external automation path, use deterministic fixtures or a
reviewed non-production config:

```bash
app/bin/vuelta-scheduler-darwin-arm64 \
  --vuelta app/bin/vuelta-darwin-arm64 \
  --config ~/.config/vuelta/config.yaml \
  --failure-policy continue --findings-policy report
```

The scheduler emits one aggregate JSON document on stdout and child plans and
diagnostics on stderr. It parses only versioned JSON envelopes, passes each
ready result's exact `directory` plus `snapshot_id`, updates one snapshot per
process, and returns non-zero for aggregated scan/update failures.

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
