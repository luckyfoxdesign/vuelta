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

1. **Explicit `--stack <value>`** on the invocation. Only applies to
   first-run onboarding (see below for an already-configured project).
2. **Persisted `.vuelta.yaml` `workspace.stack`**, when the project is
   already onboarded. Re-validated for drift on every scan (see below).
3. **Interactive prompt**, only when stdin is a real terminal and
   `--no-input`/`--json` were not passed.
4. **Fail fast**, otherwise. The error names the exact next step: the
   `--stack` value to pass, or the `workspace.stack` field to edit directly
   in `.vuelta.yaml`. It never just lists detected options with no path
   forward.

`--stack` is scoped to resolving first-run ambiguity, the same as `project
add --stack`. It does not silently rewrite an already-configured project:
passing a `--stack` that disagrees with a persisted value is a fail-fast
error naming both ways to change it (remove `.vuelta.yaml` and re-run with
`--stack`, or hand-edit `workspace.stack`). A full automatic workspace
rebuild on stack change was considered and rejected: `workspace.stack`
change also invalidates `package_manager`, `allowed_changed_paths`, the
verification profile, and (for docker) `docker_images` — fields that cannot
be safely regenerated from a bare stack string, and this repo's convention
is that `.vuelta.yaml` changes are reviewed diffs, not silent rewrites.

## Drift detection

`.vuelta.yaml` is not re-created once it exists, so a persisted
`workspace.stack` can go stale as a project's toolchain evolves (e.g. a
`pyproject.toml` is added to a project onboarded as `docker`). On every scan
that loads an existing project config, Vuelta re-runs the same root
detection used for onboarding and compares the result to the persisted
stack:

- **Exact single match** (freshly detected stacks are exactly
  `{workspace.stack}`) — no drift, scan proceeds silently.
- **Anything else** (the persisted stack is no longer detected, or new
  candidate stacks now exist alongside it) — drift:
  - **Interactive**: a non-fatal warning is added to the scan's warnings
    (surfaced the same way as other onboarding warnings, in text and JSON
    output).
  - **`--no-input` / `--json` / non-tty**: fails closed with a non-zero
    exit and the same actionable message (remove `.vuelta.yaml` and re-run
    with `--stack`, or edit `workspace.stack` directly) — never a silent
    scan against a stale stack.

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
