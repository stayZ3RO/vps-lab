"""Adapt the published Caddyfile plus the Stage 2a snippet without starting Caddy."""
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
HOSTS = ('status.chrisalorenzo.com', 'ntfy.chrisalorenzo.com', 'a.chrisalorenzo.com')


def handlers(value):
    if isinstance(value, dict):
        if 'handler' in value:
            yield value['handler']
        for child in value.values():
            yield from handlers(child)
    elif isinstance(value, list):
        for child in value:
            yield from handlers(child)


def site_routes(value, host):
    if isinstance(value, dict):
        if any(host in match.get('host', []) for match in value.get('match', [])):
            yield value
        for child in value.values():
            yield from site_routes(child, host)
    elif isinstance(value, list):
        for child in value:
            yield from site_routes(child, host)


class CrowdsecOrder(unittest.TestCase):
    def test_bouncer_precedes_redirects_and_handlers(self):
        snippet = (ROOT / 'configs/crowdsec/caddy/crowdsec-bouncer.snippet.example').read_text()
        global_part, site_part = snippet.split('# 2.', 1)
        # Snippet parts are directly pasteable; discard explanatory comment lines.
        global_part = '\n'.join(line for line in global_part.splitlines() if not line.lstrip().startswith('#'))
        site_part = '\n'.join(site_part.splitlines()[1:])
        config = (ROOT / 'configs/caddy/Caddyfile').read_text()
        config = config.replace('{\n', '{\n'+global_part+'\n', 1)
        for host in HOSTS:
            config = config.replace(host+' {\n', host+' {\n'+site_part+'\n')
        env = dict(os.environ, ACME_EMAIL='test@example.org', SITE_DOMAIN='example.org',
                   CROWDSEC_API_KEY='synthetic-not-a-secret')
        with tempfile.TemporaryDirectory() as tmp:
            file = Path(tmp) / 'Caddyfile'
            file.write_text(config)
            result = subprocess.run([os.environ.get('CADDY', 'caddy'), 'adapt', '--config', str(file),
                                     '--adapter', 'caddyfile'], env=env, capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            adapted = json.loads(result.stdout)
        for host in HOSTS:
            with self.subTest(host=host):
                routes = list(site_routes(adapted, host))
                self.assertEqual(len(routes), 1, host)
                chain = list(handlers(routes[0]))
                self.assertIn('crowdsec', chain, host)
                for terminal in ('static_response', 'reverse_proxy'):
                    if terminal in chain:
                        self.assertLess(chain.index('crowdsec'), chain.index(terminal), (host, chain))
                self.assertIn('reverse_proxy', chain, host)


if __name__ == '__main__':
    unittest.main()
