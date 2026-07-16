# Constrain GitHub token destination

**Commits:**
- app `0f70e40` — "fix: constrain GitHub token destination to approved origin"

## What Changed

- `githubalerts.Client` now derives one approved HTTPS origin from the validated `api_url` and requires same-origin for every request, including `Link: rel="next"` pagination; malformed or cross-origin next-page URLs fail closed instead of being followed.
- The client's HTTP boundary always disables redirect following (`CheckRedirect: ErrUseLastResponse`), so a credential-bearing request can never be replayed to another origin via a 3xx response.
- `token_env` is restricted to a fixed allowlist (`GITHUB_TOKEN`, `GH_TOKEN`, `VUELTA_GITHUB_TOKEN`), enforced both in the client and in `config.Validate()` for `dependency_source: github-dependabot`.
- `config.Validate()` also rejects `api_url` values using HTTP, userinfo, non-443 ports, or a query/fragment, without echoing the raw (possibly credential-bearing) URL in errors.
- Added hard caps: 10 pagination pages, 4 MiB response body, 1000 decoded alerts per scan, each failing with a bounded error.
- Regression tests cover cross-origin Link/redirect rejection (second origin receives zero requests), the URL/token-env validation table, and the pagination/body/alert limits; all errors are asserted to never leak the fake test token.

[Full plan](../long/16-07-26-app-constrain-github-token-destination.md)
