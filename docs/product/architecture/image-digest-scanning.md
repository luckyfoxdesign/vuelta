---
type: architecture
status: done
project: app
created: 2026-11-26
related_code:
  - app/cmd/vuelta/scan_image.go
  - app/internal/vulnscan/built_image.go
  - app/internal/scancontainer/scancontainer.go
---

# Full published image scans (SM-08)

`vuelta scan image` scans a published image's merged filesystem, including
application layers, for OS and language package vulnerabilities. It does not
build applications or discover repositories, read Docker credentials, or access
production. Repository scans retain their existing base-image/OS contract.

## CI invocation

After the application's own CI builds and publishes its image, pass its exact
registry digest and target platform to Vuelta. The runner needs its existing
Vuelta machine configuration with an approved Docker endpoint and managed
egress. Vuelta's scanner image remains digest pinned.

```sh
vuelta scan image \
  --config /path/to/reviewed-vuelta-config.yaml \
  --allow-repository ghcr.io/example/application \
  --timeout 10m \
  --fail-on vulnerabilities < artifact-metadata.json > image-report.json
```

Output is always JSON. No `--json` flag is required. Exit codes: 0 for a
completed scan (findings remain exit 0 without `--fail-on vulnerabilities`),
2 for invalid input/configuration, 4 for unavailable Docker trust, 5 for
findings with that flag, 6 for failed/partial scans or failed cleanup.
CI must retain the report even on a nonzero exit and must not treat a missing
report as clean. Standard errors contain only bounded failure categories.

## Input contract, schema_version 1

The only metadata input is stdin, limited to 64 KiB, exactly one JSON document.
Unknown fields are rejected; export only the listed metadata from SM-01 rather
than forwarding raw Docker inspect, container environment, or server config.

```json
{
  "schema_version": 1,
  "artifact": {
    "project": "api",
    "sha": "bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb",
    "image": "ghcr.io/example/application@sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
    "platform": "linux/amd64"
  },
  "production": {
    "project": "api",
    "sha": "bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb",
    "image": "ghcr.io/example/application@sha256:cccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccc",
    "platform": "linux/amd64",
    "observed_at": "2026-11-26T10:00:00Z"
  }
}
```

The digests above are placeholders. `artifact` is the image to scan; it can
come from CI or a reviewed inventory export. `production` is optional comparison
metadata for the same project. Both require full lowercase 40/64-character Git
SHAs, exact lowercase sha256 image digests and `linux/amd64` or `linux/arm64`.
`production.observed_at` is required and cannot be more than five minutes in
the future. Consumers decide whether an observation is recent enough for their
maintenance policy; the scan does not refresh server observations.

`--allow-repository` is repeatable and comes from reviewed worker/CI policy,
independently of the untrusted export. Exact canonical `ghcr.io/owner/repository`
and `registry-1.docker.io/owner/repository` names are supported by existing
managed egress. No tags, registry aliases, URLs, ports, wildcard matching,
embedded credentials or private-registry credential fallback are accepted.
Private images need a separately agreed credential contract.

## Output and SM-06c consumption

The separate version-1 report contains `artifact`, optional `production`,
`production_comparison`, `scanned_at`, `scanner_image`,
`database_updated_at`, `database_max_age_hours`, `coverage`, `status`, optional
`error`, and `findings`. Findings reuse the existing version-1 JSON fields;
`kind` is `image` and `image` contains the exact scanned repository@digest.

`production_comparison` is `not_provided`, `different`, or `matches_export`.
Matching requires equal project, SHA, repository/digest and platform. A CI scan
of another digest never confirms production, even if it reports no findings.
`matches_export` compares caller-supplied metadata only: it does not attest Git
provenance, authenticate the inventory, or prove what is running now. Worker
SM-06c should associate issues with project/digest/platform, retain both
identities on mismatch, and consume only reviewed SM-01 metadata. A production
scan requires a separate invocation with the exported production artifact as
`artifact`; no server access is granted to the worker.

Successful `status` is `clean` or `findings`. A `failed` or `partial` status
always returns an error. `coverage.os` and `coverage.libraries` begin as
`unknown`; inventory validation yields `detected`, `missing_metadata`, or
`end_of_support` (OS). Version-2 Trivy image identity, matching digest/platform,
OS identity, and valid package inventories for both OS and language classes
are required. Missing or malformed metadata, an unsupported schema or EOL OS
cannot yield clean success. Findings parsed before a coverage error remain in
the partial report. This is deliberately conservative: an OS-only or scratch
image without both inventories is partial, even if it legitimately has no
packages of one class. `detected` means metadata was detected and scanned,
not proof that every possible package format was recognized.

Vulnerability DB freshness comes from the verified managed database cache,
or an explicit report timestamp when present. A missing timestamp is never
replaced with the scan time. The configured maximum must be 1–168 hours.
Trivy's Java package index is ephemeral and fetched through the approved
registry; `database_updated_at` describes the vulnerability DB, not that index.

## Container boundary and verification

The scanner receives an empty input archive and an exact remote image reference.
It runs as a non-root user, with a read-only root filesystem, dropped
capabilities, bounded memory/output and allowlisted egress. There is no Docker
socket or host credential/config mount. The vulnerability DB is the existing
managed volume; cache siblings (including Java metadata) live in a writable
tmpfs. Docker credential discovery points to an empty ephemeral path.

Trivy flags explicitly select `vuln`, `os,library`, full package inventories,
remote source and platform. Image scans inspect installed packages, including
installed development packages; the pinned image subcommand does not accept
the lockfile-oriented `--include-dev-deps` flag. Project scanner config
and ignore files are replaced with `/dev/null`. The flag meanings follow
[Trivy's image CLI reference](https://trivy.dev/docs/v0.69/guide/references/configuration/cli/trivy_image/);
image identity and inventory checks follow its
[report model](https://github.com/aquasecurity/trivy/blob/main/pkg/types/report.go).

Deterministic synthetic digest-pinned report fixtures cover an application-layer
vulnerability, clean inventories, arm64, unavailable digest, stale/missing DB
timestamps, incomplete/mismatched metadata and differing CI/production
identities. They validate scanner argv and parsing without registry access;
they are not live registry acceptance tests. The production database-cache path
is also tested with a verified-cache stand-in. Docker test/lint/build checks
remain the required local verification commands.

Live Linux/amd64 registry acceptance, immutable public fixtures, independent
artifact checksum verification and the SM-06c handoff are recorded in
[SM-08a evidence and delivery](image-scan-live-acceptance.md).
