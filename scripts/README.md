# Scripts 🧰

## Available Tooling

| File | Purpose | Where it runs |
|---|---|---|
| [check.sh](check.sh) | Run the local repository checks | Workstation |
| [check-caddy-sites.py](check-caddy-sites.py) | Compare active Caddy site hosts with the README exposure table | Repository checks |
| [check-state-claims.py](check-state-claims.py) | Keep phase claims in the project status file | Repository checks |
| [check-relative-links.py](check-relative-links.py) | Check tracked Markdown links; `--self-test` checks the parser | Workstation and the Forgejo `validate` workflow |
| [backup-umami.sh](../configs/umami/backup-umami.sh) | Write and verify a PostgreSQL custom-format dump and SHA-256 sidecar; keep 14 days locally. Writes to `UMAMI_BACKUP_DIR`, default `/opt/stayz3ro/backups/umami` | VPS after explicit installation |
| [tests/test-backup-umami.sh](tests/test-backup-umami.sh) | Run `backup-umami.sh` against stub `docker` and `date` in a temporary `UMAMI_BACKUP_DIR`; check dump, sidecar, retention boundary and that a failed archive check keeps the previous backup | Repository checks (`check.sh`) |
| [tests/test_caddy_sites.py](tests/test_caddy_sites.py) | Regression tests for `check-caddy-sites.py` | Repository checks (`check.sh`) |
| [umami-backup.service](../configs/umami/umami-backup.service) | Run the backup script | Host systemd service |
| [umami-backup.timer](../configs/umami/umami-backup.timer) | Schedule the service daily at 03:30 UTC | Host systemd timer |

The [Umami deployment guide](../docs/phase-4-docker-app-deployment/step-by-step.md)
contains installation and verification steps. The tooling is committed;
[Current Status](../phase-state.md#next-workstream) tracks execution evidence
still needed. Do not run host backup or deployment commands as local docs checks.

## Local Documentation Checks

```sh
sh scripts/check.sh
```

## Script Safety Rules

- Keep secrets out of scripts; use private host environment files.
- Use public-safe placeholders in examples.
- Prefer read-only checks for validation.
- Label mutating host commands and follow their deployment guide.
- Verify a database dump before replacing the previous artifact.

Health checks, general restore drills and additional deployment automation
remain future work. Add them to this inventory when actual scripts exist.
