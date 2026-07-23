---
type: done_long
status: done
project: app
created: 2026-07-19
area:
  - cli
  - configuration
  - compatibility
  - usability
related_code:
  - app/cmd/vuelta
  - app/internal/config
  - app/internal/configinit
related_docs:
  - docs/done/long/19-07-26-app-phase1-1-scan-failopen-audit.md
  - docs/backlog/todo/19-07-26-app-phase1-6-adhoc-docker-scan-bootstrap.md
source:
  kind: observation
---

**Commits:**
- app `3b1926d` — "feat: version config schema"

# Version the Vuelta config schema and reject legacy configs clearly

**Status:** completed with the minimum needed for test-only configs.
**Order:** фаза 1, шаг 7 — после стабилизации endpoint/egress/config-контракта
шага 6; до парковки старого phase-2 кода и финального Linux smoke.

## Goal

Make config compatibility explicit without building migration machinery before
there are real user installations. Generated configs declare one schema
version; old test configs fail before target selection or Docker access and
tell the operator how to recreate them.

## Reproduction

The previous binary rejected the default user config before target selection:

```text
config_unreadable: field enabled not found in type config.VulnScanConfig
field tool not found in type config.VulnScanConfig
field enabled not found in type config.GithubAdvisoriesConfig
field test not found in type config.Workspace
```

An explicit temporary config allowed scanning, proving that the project and
Docker runtime were not the cause. The previous error was fail-closed, but its
only recovery hint was to create or select another config.

## Design

- Add a required top-level integer `schema_version` to generated and example
  configs.
- Support only the current schema version.
- Check the version before strict field decoding so an old config receives one
  actionable error instead of a list of renamed/deleted YAML fields.
- Do not add `config migrate`, historical decoders, automatic conversions, or
  backup policy while installations and projects are test-only.
- Recovery is explicit: preserve settings that are still needed, then run
  `vuelta config init --replace --config PATH`.
- Never print config values or dereference environment-variable names.

## Implementation Steps

1. Add the current version to the config model and all newly generated configs.
2. Reject missing and unsupported versions before decoding the full schema.
3. Document explicit recreation and cover the behavior with focused tests.

## Definition Of Done

- [x] `config init` and the checked-in example emit the current
  `schema_version`.
- [x] Missing or unsupported versions receive an actionable recreation command
  instead of raw unknown-field errors.
- [x] Strict decoding remains enabled for the current version.
- [x] Rejection is read-only and happens before target selection or Docker
  access.
- [x] Diagnostics do not include config values or inspect named environment
  variables.

## Regression Tests

- Missing version with legacy/unknown fields.
- Unsupported future version.
- Current version with strict unknown-field rejection.
- Generated config contains the current version and still validates.
- Existing protected-file mode and symlink tests continue to pass.

[Short summary](../short/19-07-26-app-phase1-7-config-schema-migration.md)
