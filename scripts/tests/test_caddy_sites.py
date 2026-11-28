"""Pin the deployed site inventory separately from prepared admin routes."""
import importlib.util
import io
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import patch

spec = importlib.util.spec_from_file_location(
    "caddy_sites", Path(__file__).resolve().parents[1] / "check-caddy-sites.py")
checker = importlib.util.module_from_spec(spec)
spec.loader.exec_module(checker)


class CaddySitesTests(unittest.TestCase):
    def check_sites(self, config, rows):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / ".env.example").write_text("SITE_DOMAIN=example.com\n")
            (root / "Caddyfile").write_text(config)
            (root / "README.md").write_text(
                "## What is exposed\n\n| Surface | Exposure |\n|---|---|\n" + rows)
            output = io.StringIO()
            with patch.object(checker, "CONFIG", root), redirect_stdout(output), redirect_stderr(output):
                status = checker.main()
            return status, output.getvalue()

    def test_missing_tracker_is_not_exempt(self):
        status, output = self.check_sites("status.example.com {\n}\n",
            "| https://status.example.com | Public |\n| https://a.chrisalorenzo.com | Public tracker |\n")
        self.assertEqual(status, 1)
        self.assertIn("Missing from Caddyfile: a.chrisalorenzo.com", output)

    def test_prepared_admin_is_not_a_deployed_site(self):
        rows = ("| https://a.chrisalorenzo.com | Public tracker |\n"
                "| https://admin.example.com | Prepared, not deployed; not served by this VPS |\n")
        config = "a.chrisalorenzo.com {\n}\n# admin.example.com {\n# }\n"
        status, output = self.check_sites(config, rows)
        self.assertEqual(status, 0)
        self.assertEqual(output, "Caddy sites match the README.\n")
        status, output = self.check_sites(config.replace("# ", ""), rows)
        self.assertEqual(status, 1)
        self.assertIn("Missing from README: admin.example.com", output)
