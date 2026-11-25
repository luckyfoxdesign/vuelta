---
type: architecture
status: done
project: app
created: 2026-07-24
area:
  - architecture
  - scanning
  - updates
  - extensibility
  - security
source:
  kind: task
---

# Built-in ecosystem adapters

**Decision:** ecosystem adapters remain in the `app` repository. They have a
stable internal boundary that can later become a versioned external protocol,
but they are not independently released Go modules or in-process plugins.

The extension unit is one `stack/package_manager` pair, such as `node/npm` or
`python/uv`, rather than an entire language.

## Dependency direction

```text
internal/ecosystem             stable keys, data types, capability interfaces
          ↑
internal/ecosystems            concrete built-in adapters and shared parsers
          ↑
internal/ecosystems/catalog    explicit deterministic construction
          ↑
config / onboarding / scaninput / toolchain / updater / CLI
```

The catalog is constructed explicitly. There is no global mutable registry,
`init()` registration, filesystem discovery, or project-controlled plugin
loading.

## Built-in contract matrix

| Pair | Root detection and exact candidate input | Optional reviewed config | Lock format(s) | Scanner / release age | Mutation and intended changed paths |
|---|---|---|---|---|---|
| `node/npm` | `package.json` + `package-lock.json` | `.npmrc` | `npm-v2`, `npm-v3` | installed `ncu`; supported | candidate-bound `ncu`, then `npm install`; both input files |
| `node/pnpm` | `package.json` + `pnpm-lock.yaml` | `.npmrc`, `pnpm-workspace.yaml` | `pnpm-v6`, `pnpm-v9` | installed `pnpm`; supported | `pnpm update --lockfile-only`; both input files |
| `node/bun` | `package.json` + `bun.lock` | `.npmrc`, `bunfig.toml` | `bun-text` | unavailable before Docker | no scan/update capability; `vuelta fix` only: native `bun install --lockfile-only --ignore-scripts` in `bun-fix.Dockerfile`; both input files |
| `python/poetry` | `pyproject.toml` + `poetry.lock` | `poetry.toml` | `poetry-v2` | installed Poetry; unavailable | candidate-bound `poetry add`; both input files |
| `python/uv` | `pyproject.toml` + `uv.lock` | none | `uv-v1` | installed `uv`; unavailable | candidate-bound `uv add --no-sync`; both input files |
| `python/pip-tools` | detect `requirements.in`; scan requires `requirements.in` + `requirements.txt` | `pip.conf` | `requirements` | `vuelta-pip-tools-scan`; unavailable | exact-pin rewrite + `pip-compile`; both input files |
| `python/requirements` | `requirements.txt`; optional root `pyproject.toml` supplies only `project.requires-python` | none | `requirements-direct` | `vuelta-pip-tools-scan`; unavailable | scan-only; only the reviewed requirements graph enters the scanner |

Node defaults support runtime families 20, 22, and 24. Python uses one
versioned, immutable runtime policy shared by Poetry, uv, pip-tools, and the
scan-only requirements adapter. Runtime constraints select the highest
compatible reviewed family; project input cannot add a family or choose an
arbitrary image.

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

Lifecycle fields record the upstream status reviewed when the catalog changed;
they are not refreshed or enforced from network data at scan time. A family is
removed only by a reviewed catalog change after upstream EOL or when the pinned
scanner toolchain no longer passes both supported Docker platforms. Python
3.10 is therefore scheduled for explicit review by October 2026.

The Python policy is the source for adapter resolution, diagnostics, unit-test
matrices, and acceptance boundary checks. Exact manager/scanner versions and
Docker build arguments remain owned by the corresponding adapter; operator
overrides must match the same scanner and lock-format policy. Run
`scripts/sync-python-runtime-policy.py` from the workspace root to fail on
documentation drift, or add `--write` to refresh the generated tables.

## Capability boundary

Every adapter exposes identity plus only the capabilities it implements:

- bounded root detection;
- exact candidate/dependency input contracts;
- constraints parsing and operator-profile validation;
- embedded toolchain and scanner specifications;
- structured candidate decoding;
- direct/transitive/unknown ownership plus optional authoritative publication
  and yanked metadata;
- optional full and candidate-bound mutation specifications;
- intended changed paths;
- optional verification-command mapping.

`python/requirements` deliberately has no mutation capability. `node/bun`
deliberately has no scanner, decoder, update toolchain, or update mutation
capability until a proxy-compatible scanner with stable structured output
exists. Callers detect these absences through typed fail-closed capability
errors.

### Vulnerability repair (`vuelta fix`)

Decision (2026-11-25): `fix` supports `node/bun` for direct dependencies.
Repair does not need a candidate scanner: the exact target version comes from
the advisory's `fixed_versions`, within the current major, so `ncu` is never
run under Bun. Repair is a separate `FixProvider` capability, admitted by
`toolchain.ValidateRepairSupport`; only `fix` sets `configinit.Input.Repair`.
`scan`, `update`, `init` and snapshots keep `ValidateManagerSupport` and still
reject Bun with the `candidate-scanner` capability error.

For Bun the mutation is the manifest rewrite plus
`bun install --lockfile-only --ignore-scripts`, run in `bun-fix.Dockerfile`
(pinned `oven/bun:<packageManager version>`, user `10001:10001`) behind the
mandatory egress proxy. The lockfile is then re-inspected, and the candidate is
rescanned; any failure leaves the host files untouched. Transitive-only
findings are reported as `needs_parent_upgrade` because Bun cannot pin one
transitive version without overrides.

For npm transitive repairs, the adapter supplies preparation argv that
temporarily installs the exact target as a direct dependency, with
`--package-lock-only --ignore-scripts --save-exact`. Core saves and restores
the original manifest bytes within the private copy, then runs a second
scripts-disabled lock-only install to reconcile the lock with the original
parent requirements. The final manifest must remain byte-identical. A rescan
that still reports the original transitive finding returns
`needs_parent_upgrade`, including when a vulnerable nested copy survives next
to the target version. No candidate files return to the project in that case.
An accepted candidate must contain the exact target, remove the original
finding, and introduce no findings absent from the baseline scan.

Retry on a vulnerable candidate (decision 2026-11-25): the first target is the
lowest version that closes every original finding, but that version can carry a
finding of its own. When the only problem of a candidate is new findings in the
same package, `fix` takes the lowest version strictly above the current target,
inside the same major, from those findings' own `fixed_versions` and builds a
fresh candidate from the untouched project. Any new finding in another package,
a finding without such a version, or a remaining original finding rejects the
candidate without retry. There is deliberately no attempt cap: each target is
strictly higher and bound to one major, so the chain is finite, and the run is
bounded by the command timeout and cancellation. Only an accepted candidate is
copied back; otherwise the files stay byte-identical. `fix --json` reports the
version actually written (or last tried on rejection) as `target_version` on
`fixed` and `skipped` entries.

## Security ownership

Adapters return immutable data and reviewed argv vectors. They cannot express
or control:

- a shell command or inherited environment;
- a host executable, host path mount, Docker socket, or Docker network;
- registry/proxy endpoints or credentials;
- container user, privilege escalation, or disabled hardening;
- Git operations, sandbox creation, snapshot storage, or final diff approval.

Core continues to own bounded root readers, scan archives, container execution,
egress, resource/output limits, snapshot binding, sandboxing, Git, and changed
path validation. Core validates adapter output before executing it.

Snapshot toolchain identity now binds `adapter_id` and `adapter_version`.
Format-7 snapshots written before this decision remain readable through their
existing short TTL using the legacy identity hash; every new snapshot includes
the adapter binding and fails closed if it changes.

## Adding a built-in adapter

1. Add one concrete adapter constructor under `app/internal/ecosystems/`.
2. Add exactly one explicit entry to `app/internal/ecosystems/catalog.New`.
3. Provide only the capabilities supported by the pair; omit mutation for
   scan-only pairs.
4. Add scanner Dockerfile/helpers under `app/scanner-images/` when a new exact
   image contract is required.
5. Add root-only fixtures for valid, malformed, oversized, and symlink inputs.
6. Add the adapter to the shared contract test and hostile-output decoder
   cases.
7. Add real-engine scan/update coverage for exact image, argv, user,
   read-only/noexec, proxy/egress, and output semantics.
8. Review the adapter for attempts to broaden inputs, commands, changed paths,
   registry access, or execution authority.

Adding a pair must not require a new manager-specific table or branch in
config, onboarding, scanner, scaninput, toolchain, updater, or CLI
orchestration.

## Future external adapters

A separate repository becomes useful only with an independent release cycle,
third-party authors, multiple consumers, or loading without rebuilding Vuelta.
That requires a separate design for a versioned RPC/JSON protocol, provenance
and signing, capability negotiation, isolation, and trust policy. Importing
arbitrary external Go packages into the Vuelta process is not an acceptable
security boundary.
