# Phase 3 - Reverse Proxy & HTTPS

![Status](https://img.shields.io/badge/status-complete%202026--08--30-success)
![Proxy](https://img.shields.io/badge/proxy-Caddy-blue)
![TLS](https://img.shields.io/badge/tls-Let's%20Encrypt-success)
![Domain](https://img.shields.io/badge/domain-stayz3ro.dev%20%28historical%29-purple)

## Purpose

This diagram records the public HTTPS edge as deployed in Phase 3 on
2026-08-30.

A single reverse proxy (Caddy) terminates TLS for `status.stayz3ro.dev` and
reverse-proxies it to Uptime Kuma on the internal `web` Docker network.
`apps` and `api` routes were staged as comments. The apex and `www` were
never served by this VPS.

The original build targeted the `stayz3ro.dev` apex with a static landing
page. That design was abandoned before deployment, when the apex moved to
the blog on Cloudflare Pages (`CHANGELOG.md`, Phase 3 section, correction
dated 2026-08-30). This diagram shows the deployed design, not the abandoned
one.

This is a historical diagram. Since the 2026-10-04 domain move, the public
status page is `status.chrisalorenzo.com`, `status.stayz3ro.dev` only
redirects to it, and origin HTTP/HTTPS accepts Cloudflare ranges only. See
[phase-state.md](../phase-state.md) for the current layout and
[Phase 4 diagram](phase-4-docker-app-deployment.md) for the current request
flow.

---

## Request Flow (2026-08-30)

    Internet User
         |
         |  https://status.stayz3ro.dev
         v
    Public DNS Resolver  ->  Cloudflare zone, status A record  ->  Netcup VPS public IP
         |
         v
    Netcup VPS - edge-vps
         |
         ├── UFW: 80/tcp, 443/tcp public (SSH is Tailscale only)
         |
         v
    Caddy container  (published on 80 / 443 / 443-udp)
         |
         ├── :80  ->  308 redirect to :443
         ├── automatic Let's Encrypt cert  (tls-alpn-01 challenge observed on :443)
         ├── 2026-08-30 runtime log -> /var/log/caddy/access.log
         |      no per-site request log in that build
         |
         ├── status.stayz3ro.dev   ->  reverse_proxy  uptime-kuma:3001
         |
         └── [staged, commented out]
                apps.stayz3ro.dev    ->  reverse_proxy  app:3000
                api.stayz3ro.dev     ->  reverse_proxy  api:8000
                     |
                     v
             internal "web" Docker network
             (backend ports never published to the host)

The published Caddyfile since 2026-12-19 writes the runtime log to
`/var/log/caddy/caddy.log` and per-site request records to
`/var/log/caddy/access.log`. See [configs/caddy/README.md](../configs/caddy/README.md).

---

## Administrative Access (unchanged from Phase 2)

    Admin Workstation
         |
         | Tailscale
         v
    Netcup VPS Tailscale IP
         |
         | SSH
         v
    edge-vps

---

## Exposure Model After Phase 3 (2026-08-30)

| Traffic | Exposure |
|---|---|
| HTTP (80) | Public, redirects to HTTPS |
| HTTPS (443) | Public, `status.stayz3ro.dev` (Uptime Kuma) |
| `stayz3ro.dev` apex and `www` | Not served by this VPS (Cloudflare Pages blog at the time) |
| `apps` / `api` | Not routed (staged in Caddyfile) |
| Backend app ports | Internal Docker network only, never published |
| Caddy admin API | Disabled |
| SSH | Tailscale only |

---

## Design Decisions

| Decision | Reason |
|---|---|
| Caddy over NPM / Traefik | One config file, automatic TLS, no admin port, no database. Smallest attack surface on a public node |
| Uptime Kuma as the first public service | The apex went to the blog before deploy; Kuma gave HTTPS a real, monitored service to serve |
| `admin off` | The Caddy admin API is not needed and should not be listening |
| Global JSON runtime log to a file | 2026-08-30: runtime events only, no per-site request log. Since 2026-12-19 each active site imports `access_log` |
| Backend routes staged but commented | Keeps later wiring visible without exposing anything early |
| `caddy_data` named volume | Persists issued certs and ACME account across restarts; avoids Let's Encrypt rate limits |

---

## Next Architecture Layer

**Phase 4 - Docker App Deployment**

That phase brought up Umami on the `web` network and its public tracker
route. See the [Phase 4 diagram](phase-4-docker-app-deployment.md).
