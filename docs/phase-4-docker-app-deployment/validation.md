# Phase 4 - Validation Evidence 📸

![Status](https://img.shields.io/badge/status-deployment%20recorded-success)
![App](https://img.shields.io/badge/app-Umami-success)
![Domain](https://img.shields.io/badge/domain-a.chrisalorenzo.com-purple)

## Recorded Deployment

[CHANGELOG.md](../../CHANGELOG.md#2026-10-14-umami-deployed-public-record-proxied)
records Umami 3.4.0 and PostgreSQL 16 running behind Caddy on 2026-10-14,
tracker paths only on the public host, tailnet-only administration, and
certificate issuance after switching the public record to the Cloudflare
proxy. Origin HTTP/HTTPS accepts Cloudflare ranges only.

The tables below describe the current contract from
[the Umami configuration](../../configs/umami/README.md) and
[deployment guide](step-by-step.md). A committed configuration or procedure
is not execution evidence. Checks beyond the deployment record remain open
until their results are recorded.

## Caddy comparison result, 2026-11-28

The owner compared the live Caddyfile with the repository copy at
`d07c9d7` using a read-only comparison. The temporary copy was removed.
Only these differences were reported:

- `a.chrisalorenzo.com` is active on the VPS. It imports the security
  headers, proxies only `/script.js` and `/api/send` to the tracker
  backend, and returns 404 for every other path. The repository copy
  still had that block commented out.
- The `kuma.chrisalorenzo.com` and `umami.chrisalorenzo.com` admin-name
  blocks were present only in the repository copy, not in the live file.

The 2026-10-25 [changelog entry](../../CHANGELOG.md#2026-10-25-tailnet-only-admin-sites-in-the-caddyfile)
records adding the admin-name configuration, not deploying it.
[Current Status](../../phase-state.md) records administration through
Tailscale Serve instead. No deployment or later removal of these two sites
is recorded. The owner's 2026-11-28 decision removes both admin-name blocks
from the repository because they are not deployed and will not be.
Administration stays on the loopback publish and Tailscale Serve.

The copy now matches the compared live file, with the tracker enabled and
the admin-name blocks removed. No VPS change was made.
Raw configuration, addresses and the private comparison output are excluded
from these notes. This comparison does not verify the outstanding response,
monitoring, backup or screenshot checks below.

## Validation Summary

| Area | Expected result | Evidence status |
|---|---|---|
| App and database | Umami 3.4.0 and PostgreSQL 16 running | Recorded 2026-10-14 |
| App networks and ports | `web` plus internal database network; loopback-only port 3000 for administration | Configured in compose; external probe result not recorded here |
| Database exposure | Internal-only network; no published database port | Configured in compose; external probe result not recorded here |
| Admin access | Tailscale Serve on 8444 reaches the loopback-backed listener | Tailnet-only administration recorded; sign-in check not recorded here |
| Admin credentials | Defaults replaced over the private path before public routing | Execution evidence not recorded here |
| DNS record | `a.chrisalorenzo.com` proxied in Cloudflare; public DNS returns edge addresses | Proxy correction recorded 2026-10-14 |
| Certificate | Valid HTTPS certificate for the tracker host | Issuance recorded 2026-10-14 |
| Tracker script | `/script.js` returns 200 with JavaScript content type | Public tracker contract recorded; response capture not included |
| Collection endpoint | `/api/send` accepts a valid site event | Public tracker contract recorded; event result not included |
| Public administration | Root, `/login` and `/api/websites` return 404 | Restricted public contract recorded; response capture not included |
| Security headers | HSTS, nosniff, DENY and Referrer-Policy on public responses | Expected from Caddy policy; response capture not included |
| Kuma monitor | `https://a.chrisalorenzo.com/script.js` is Up; root is deliberately 404 | Execution evidence not recorded here |
| Site embeds | Intended sites send events; previews outside `data-domains` do not | Execution evidence not recorded here |
| Database backups | Timer produces a dump and matching checksum; restore listing succeeds | Tooling committed; host execution evidence not recorded here |

## Evidence Still to Capture

- Stack health and loopback-only administration mapping
- Private sign-in after changing the initial credentials
- Cloudflare proxied DNS record and successful HTTPS tracker requests
- Public fallback 404 responses and inaccessible direct backend ports
- Valid site event visible in Umami
- Kuma tracker monitor and notification attachment
- Backup timer, checksum verification and restore check

No Phase 4 deployment screenshots are included yet. Add reviewed evidence
under `screenshots/phase-4-docker-app-deployment/` when available; retain the
recorded deployment date rather than treating missing screenshots as an
unexecuted deployment.

## Redaction Rules

Cover sensitive values with opaque boxes before publishing screenshots.
Exclude public origin addresses, tailnet addresses, credentials, account data,
SSH fingerprints and personal device identifiers. Keep website identifiers
out of screenshots unless the example deliberately needs a public identifier.

## Validation Result

Deployment and the DNS/certificate correction are recorded. Monitoring,
site integration, detailed response captures, backup execution and screenshots
remain unverified in this repository. [Current Status](../../phase-state.md#next-workstream)
is the canonical list of remaining work.
