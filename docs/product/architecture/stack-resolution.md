---
type: architecture
status: done
project: app
created: 2026-07-25
area:
  - architecture
  - cli
  - ux
  - dx
source:
  kind: task
---

# Deterministic stack resolution

**Decision:** ambiguous first-run stack detection (a project root matching
more than one stack, e.g. a `Dockerfile` alongside `requirements.txt`)
resolves through one fixed order, and a persisted `workspace.stack` is
re-validated against the filesystem on every subsequent scan rather than
trusted forever.

## Resolution order

For `vuelta scan`, in order:

1. **Explicit `--stack <value>`** on the invocation. It resolves first-run
   onboarding ambiguity and repairs genuine drift in an already-configured
   project (see below).
2. **Persisted `.vuelta.yaml` `workspace.stack`**, when the project is
   already onboarded. Re-validated for drift on every scan (see below).
3. **Interactive prompt**, only when stdin is a real terminal and
   `--no-input`/`--json` were not passed.
4. **Fail fast**, otherwise. The error lists exact `vuelta scan --directory
   ... --stack ... --no-input` commands for the freshly detected choices. It
   never requires deleting or hand-editing `.vuelta.yaml`.

For an already-configured project, `--stack` has deliberately narrow repair
semantics:

- when the persisted stack remains detected, the same value is a no-op and a
  different value is rejected because there is no genuine drift;
- when the persisted stack is no longer detected, an explicitly selected
  freshly detected value atomically replaces it and regenerates the dependent
  `package_manager`, `allowed_changed_paths`, verification, and `docker_images`
  policy;
- repair preserves unrelated project identity and GitHub policy, and resets
  verification to `scan_only` so a stack change cannot retain an invalid
  executable verification contract.

## Drift detection

`.vuelta.yaml` is not re-created once it exists, so a persisted
`workspace.stack` can go stale as a project's toolchain evolves (e.g. a
`pyproject.toml` is added to a project onboarded as `docker`). On every scan
that loads an existing project config, Vuelta re-runs the same root
detection used for onboarding and compares the result to the persisted
stack:

- **Membership match** (`workspace.stack` occurs anywhere in the freshly
  detected set) — no drift, scan proceeds silently. Additional signals do not
  invalidate the persisted choice; for example, `node` remains valid for
  `docker,node` after Vuelta generates project verification files.
- **Persisted stack missing from the detected set** — genuine drift:
  - **Interactive**: a non-fatal warning is added to the scan's warnings
    (surfaced the same way as other onboarding warnings, in text and JSON
    output).
  - **`--no-input` / `--json` / non-tty**: fails closed with a non-zero
    exit and the same actionable CLI repair commands — never a silent scan
    against a stale stack.

When no supported replacement signal exists, the diagnostic tells the
operator to restore a supported root manifest, lockfile, Dockerfile, or
Compose file before scanning again; Vuelta does not invent a stack value.

Drift detection currently covers the direct project-config load path
(`vuelta scan` resolving `--directory`/cwd or an explicit `--config
<project-file>`). `vuelta scan --all` onboarding of adhoc-registered
machine-scope targets does not yet re-validate drift on every run; this is
a known follow-up, not a behavior difference users are expected to rely on.

## Known limitation: `IsTerminal` and null stdin

`configinit.IsTerminal` classifies stdin as interactive whenever it is a
character device (`os.ModeCharDevice`). `/dev/null` is also a character
device, so a process whose stdin is redirected to `/dev/null` (a common
default for cron/systemd-style unattended invocations that do not
explicitly pass `--no-input`) is misclassified as interactive. This does
not hang — reads against `/dev/null` return `EOF` immediately — but it does
mean such a run gets an `EOF`-flavored prompt error instead of the clean
fail-fast message described above. Automation should always pass
`--no-input` explicitly rather than relying on stdin redirection to be
detected as non-interactive. Replacing the character-device check with a
real isatty check (e.g. `golang.org/x/term`) would need a new dependency
and touches every `configinit.IsTerminal` call site; tracked as a separate
follow-up rather than folded into this decision.
