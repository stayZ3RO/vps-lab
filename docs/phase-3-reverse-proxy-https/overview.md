# Phase 3 - Reverse Proxy & HTTPS 🔒

---

## Quick Navigation

| Page | Link |
|---|---|
| Phase 3 Home | [README](README.md) |
| Overview | [overview.md](overview.md) |
| Step-by-Step Guide | [step-by-step.md](step-by-step.md) |
| Validation Evidence | [validation.md](validation.md) |
| Architecture Diagram | [Diagram](../../diagrams/phase-3-reverse-proxy-https.md) |

---

![Status](https://img.shields.io/badge/status-complete-brightgreen)
![Proxy](https://img.shields.io/badge/proxy-Caddy-blue)
![TLS](https://img.shields.io/badge/tls-Let's%20Encrypt-success)
![Domain](https://img.shields.io/badge/domain-stayz3ro.dev-purple)

## Overview

Phase 2 pointed `stayz3ro.dev` at the VPS but nothing answered on ports 80 or
443. Phase 3 adds the HTTPS edge: a reverse proxy that terminates TLS, serves
public content, and becomes the single controlled entry point for every future
service.

The proxy is deployed as a Docker Compose stack and configured entirely from
version-controlled files.

---

## Objective

Stand up a public HTTPS entry point that:

- Serves `status.stayz3ro.dev` over TLS
- Obtains and renews certificates automatically
- Redirects all HTTP to HTTPS
- Reverse-proxies a real service (Uptime Kuma), so HTTPS is externally verifiable now
- Is pre-wired to route additional backend services **without** exposing their ports
- Produces structured JSON runtime logs (the 2026-08-30 build had no per-site request log)

Deploying applications is still out of scope - that is Phase 4. Phase 3 builds
the door they will sit behind.

---

## Why This Phase Matters

Without a reverse proxy, every service would need its own public port, its own
certificate handling, and its own exposure decisions. That does not scale and
it widens the attack surface with each app.

A single TLS-terminating proxy answers one question cleanly:

> How does public traffic reach a service safely, and how does everything
> else stay private?

---

## Reverse Proxy Selection

| Option | Assessment |
|---|---|
| **Caddy** | **Chosen.** One declarative `Caddyfile`, automatic Let's Encrypt issuance and renewal, HTTP/3, no separate admin port, no database. Minimal moving parts on a public node. |
| Nginx Proxy Manager | GUI-driven, but adds a database and an admin dashboard port. That dashboard would then need Tailscale-only lockdown, which cuts against the management-plane model from Phase 2. The database stores proxy configuration, not logs. |
| Traefik | Strong Docker-native option and a common Kubernetes ingress controller. Heavier configuration model than needed for a single-service start. A sensible later exercise when the Kubernetes track begins. |
| Plain Nginx | Full control, but manual certificate automation (certbot) and more config for the same result. |

Access logging is a configuration choice, not a reason to run a heavier
proxy. The 2026-08-30 build had only a global `log` block and wrote no
per-request records. Since 2026-12-19 each active site imports `access_log`.

---

## What Was Built

### TLS-Terminating Edge

Caddy runs as a single container publishing only:

| Port | Purpose |
|---|---|
| 80/tcp | HTTP, redirect to HTTPS (also available for the HTTP-01 challenge) |
| 443/tcp | HTTPS |
| 443/udp | HTTP/3 |

Certificates for `status.stayz3ro.dev` are issued and renewed automatically
by Caddy. Caddy chooses the ACME challenge; the recorded issuance on
2026-08-30 used `tls-alpn-01` on port 443 (validation screenshot 02). No
challenge type is forced in the Caddyfile. The ACME
account and issued certificates persist in the `caddy_data` named volume so
restarts do not trigger re-issuance.

### Public Content

| Host | Behaviour |
|---|---|
| `status.stayz3ro.dev` | 2026-08-30: reverse-proxied to the `uptime-kuma` container on the internal `web` network. Since 2026-10-04: 301 redirect to `status.chrisalorenzo.com` |

Uptime Kuma is the first real service behind the proxy. The public surface
is one monitored, actively-updated service, not a static placeholder page.

### Response Hardening

Every response carries:

- `Strict-Transport-Security` (1 year, includeSubDomains)
- `X-Content-Type-Options: nosniff`
- `X-Frame-Options: DENY`
- `Referrer-Policy: strict-origin-when-cross-origin`
- `Server` header removed

### Staged Backend Routes

`apps.stayz3ro.dev` and `api.stayz3ro.dev` are present in the `Caddyfile` as
commented `reverse_proxy` blocks for future services. Once a matching
container joins the internal `web` Docker network, the block is uncommented.
Backend ports are never published to the host.

### Runtime Logging

On 2026-08-30 the runtime log was `/var/log/caddy/access.log` and held TLS,
ACME and server events, not one record per HTTP request. Since 2026-12-19
`configs/caddy/Caddyfile` writes the runtime log to `caddy.log` and one
request record per request to `access.log`.

---

## Exposure Model After Phase 3

| Surface | Exposure |
|---|---|
| HTTP / HTTPS | Public |
| `status.stayz3ro.dev` (Uptime Kuma) | Public (redirect-only since 2026-10-04) |
| `stayz3ro.dev` apex / `www` | Not served by this VPS. Cloudflare Pages (blog) on 2026-08-30; Cloudflare 301 redirect to `blog.chrisalorenzo.com` since 2026-10-04 |
| `apps` / `api` | Not routed yet |
| Backend application ports | Internal Docker network only |
| Caddy admin API | Disabled |
| SSH | Tailscale only (unchanged) |
| Databases | Not present yet; will stay on internal networks |

---

## Validation Evidence

Phase 3 is validated with:

- External `curl -I` showing HTTP 308 -> HTTPS and a valid certificate chain
- Browser padlock on `https://status.stayz3ro.dev`, loading Uptime Kuma
- Security headers in the response
- Certificate issuance lines in the bind-mounted runtime log
  (`sudo grep -i certificate logs/access.log`), not `docker compose logs`,
  because the 2026-08-30 global `log` block sent Caddy's own output to that file
- The JSON runtime log receiving entries on 2026-08-30 (TLS and ACME events;
  that capture has no request records)
- A port scan / `curl` confirming no backend ports answer publicly

See [validation.md](validation.md).

---

## Related Documentation

| Document | Purpose |
|---|---|
| [Step-by-Step Guide](step-by-step.md) | Commands and implementation flow |
| [Validation Evidence](validation.md) | Screenshots and verification |
| [Architecture Diagram](../../diagrams/phase-3-reverse-proxy-https.md) | HTTPS edge and request flow |
| [Caddy Config](../../configs/caddy/) | Caddyfile, compose stack, env template |

---

## Key Takeaway

Phase 3 does not add every future service, but it does put one real,
monitored service in front of the public: Uptime Kuma at
`status.stayz3ro.dev` (now served as `status.chrisalorenzo.com`).

It establishes the rule every later phase depends on:

> Public traffic enters through exactly one hardened, TLS-terminating proxy.
> Everything else stays private.
