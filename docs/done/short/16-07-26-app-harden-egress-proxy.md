---
type: done_short
status: done
project: app
created: 2026-07-16
area:
  - security
related_code:
  - app/egress/main.go
  - app/egress/main_test.go
  - app/compose.yml
  - app/README.md
---

# Harden Egress Proxy

**Commits:**
- app `f54e5df` — "fix: harden egress proxy"

## What Changed

- Replaced suffix hostname matching with exact scheme, hostname, and port rules, rejecting unexpected subdomains, ports, IP literals, and malformed endpoints.
- Added injectable DNS resolution that rejects private and special-use addresses, including mixed public/private answers, and dials only the validated resolved IP.
- Bounded dial, response-header, request, idle-tunnel, and absolute-tunnel lifetimes; added a global concurrency cap and deterministic bidirectional connection cleanup.
- Hardened the proxy container with a numeric non-root user, read-only filesystem, dropped capabilities, no-new-privileges, and CPU, memory, and PID limits.
- Added network-free regression coverage for exact endpoint policy, DNS safety, deadlines, concurrency, and client disconnect cleanup.

Verified with full Docker test, race, and lint suites; Compose validation; a production proxy image build; and ten repeated egress test runs.

[Full plan](../long/16-07-26-app-harden-egress-proxy.md)
