"""Compare site hosts in the public Caddyfile and the README exposure table."""
import re
import sys
from pathlib import Path
from urllib.parse import urlsplit

CONFIG = Path(__file__).resolve().parents[1] / "configs/caddy"
# Hosts documented as served but absent from the checked-in copy.
EXPECTED_DIFF = {"a.chrisalorenzo.com"}


def active_hosts(config, domain):
    hosts = set()
    depth = 0
    for raw in config.splitlines():
        line = raw.partition("#")[0].strip()
        if line == "}":
            depth -= 1
        elif line.endswith("{"):
            header = line[:-1].strip()
            if depth == 0 and header and not header.startswith("("):
                for address in header.replace("{$SITE_DOMAIN}", domain).replace(",", " ").split():
                    host = urlsplit(address if "://" in address else "//" + address).hostname
                    if not host or not re.fullmatch(r"[a-z0-9.-]+", host):
                        raise ValueError("unsupported site address in Caddyfile")
                    hosts.add(host)
            depth += 1
        if depth < 0:
            raise ValueError("unexpected closing brace in Caddyfile")
    if depth or not hosts:
        raise ValueError("incomplete or empty Caddyfile site list")
    return hosts


def documented_hosts(readme):
    section = readme.split("## What is exposed\n", 1)[1]
    table = section.strip().split("\n\n", 1)[0]
    hosts = set()
    for row in table.splitlines():
        if not row.startswith("|"):
            raise ValueError("expected the exposure table")
        _, surface, exposure, _ = row.split("|")
        if "not served by this VPS" in exposure:
            continue
        for url in re.findall(r"https?://[^`\s]+", surface):
            hosts.add(urlsplit(url).hostname)
    if not hosts:
        raise ValueError("empty exposure table")
    return hosts


def main():
    domain = re.search(r"^SITE_DOMAIN=(\S+)$", (CONFIG / ".env.example").read_text(), re.M)
    if not domain:
        raise ValueError("missing SITE_DOMAIN in .env.example")
    active = active_hosts((CONFIG / "Caddyfile").read_text(), domain[1])
    documented = documented_hosts((CONFIG / "README.md").read_text())
    missing = documented - active
    problems = {
        "Missing from Caddyfile": missing - EXPECTED_DIFF,
        "Missing from README": active - documented,
        "Stale expected difference": EXPECTED_DIFF - missing,
    }
    for reason, hosts in problems.items():
        if hosts:
            print(f"{reason}: {', '.join(sorted(hosts))}", file=sys.stderr)
    if any(problems.values()):
        return 1
    note = f" ({len(missing)} known difference)" if missing else ""
    print(f"Caddy sites match the README{note}.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
