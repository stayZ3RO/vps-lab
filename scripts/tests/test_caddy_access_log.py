"""Require per-site Caddy request logging with redaction and retention bounds."""
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CADDY = ROOT / "configs/caddy/Caddyfile"
ACQUISITION = ROOT / "configs/crowdsec/acquis.d/caddy.yaml"


class Block:
    def __init__(self, header):
        self.header = header
        self.lines = []
        self.children = []


def parse_blocks(text):
    root = Block(None)
    stack = [root]
    for raw in text.splitlines():
        line = raw.partition("#")[0].strip()
        if not line:
            continue
        if line == "}":
            stack.pop()
            continue
        if line.endswith("{"):
            node = Block(line[:-1].strip())
            stack[-1].children.append(node)
            stack.append(node)
            continue
        stack[-1].lines.append(line)
    if len(stack) != 1:
        raise ValueError("unbalanced Caddyfile braces")
    return root.children


def duration_hours(value):
    match = re.fullmatch(r"(\d+)(h|d)", value)
    if not match:
        raise ValueError(f"unsupported duration: {value}")
    amount = int(match[1])
    return amount if match[2] == "h" else amount * 24


def size_mib(value):
    match = re.fullmatch(r"(\d+)(B|KiB|MiB|GiB)", value)
    if not match:
        raise ValueError(f"unsupported size: {value}")
    scale = {"B": 1 / (1024 * 1024), "KiB": 1 / 1024, "MiB": 1, "GiB": 1024}
    return int(match[1]) * scale[match[2]]


def child(block, header=None):
    matches = [item for item in block.children if header is None or item.header == header]
    if len(matches) != 1:
        raise AssertionError(f"expected one {header!r} block, found {len(matches)}")
    return matches[0]


class CaddyAccessLogTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.blocks = parse_blocks(CADDY.read_text())
        cls.global_block = next(block for block in cls.blocks if block.header == "")
        cls.snippets = {block.header[1:-1]: block for block in cls.blocks
                        if block.header.startswith("(") and block.header.endswith(")")}
        cls.sites = [block for block in cls.blocks
                     if block.header and not block.header.startswith("(")]
        cls.logs = {block.header: block for block in cls.global_block.children
                    if block.header == "log" or block.header.startswith("log ")}

    def test_every_site_imports_shared_access_log(self):
        self.assertTrue(self.sites)
        snippet = self.snippets["access_log"]
        self.assertIn("log access", snippet.lines)
        for site in self.sites:
            with self.subTest(site=site.header):
                self.assertIn("import access_log", site.lines)

    def test_request_log_is_bounded_and_rotated(self):
        access = self.logs["log access"]
        self.assertIn("include http.log.access", access.lines)
        config = child(access, "format filter")
        self.assertIn("wrap json", config.lines)

        output = next(block for block in access.children
                      if block.header.startswith("output file "))
        parts = output.header.split()
        self.assertEqual(parts[:2], ["output", "file"])
        self.assertEqual(parts[2], "/var/log/caddy/access.log")
        options = dict(line.split(None, 1) for line in output.lines)
        self.assertNotIn("roll_disabled", options)
        self.assertNotIn("roll_keep -1", output.lines)
        self.assertLessEqual(size_mib(options["roll_size"]), 100)
        self.assertGreaterEqual(int(options["roll_keep"]), 1)
        self.assertLessEqual(duration_hours(options["roll_keep_for"]), 14 * 24)

    def test_request_log_drops_query_strings_and_credential_headers(self):
        access = self.logs["log access"]
        config = child(access, "format filter")
        fields = child(config, "fields").lines
        uri = [line for line in fields if line.startswith("request>uri ")]
        self.assertEqual(len(uri), 1)
        parts = uri[0].split()
        self.assertEqual(parts[:2], ["request>uri", "regexp"])
        self.assertTrue(parts[2].strip("\"").startswith(r"\?"))
        for header in ("Authorization", "Proxy-Authorization", "Cookie"):
            self.assertIn(f"request>headers>{header} delete", fields)
        self.assertIn("resp_headers>Set-Cookie delete", fields)

    def test_runtime_log_stays_separate(self):
        runtime = self.logs["log"]
        output = next(block for block in runtime.children
                      if block.header.startswith("output file "))
        self.assertNotIn("/var/log/caddy/access.log", output.header.split()[2])

    def test_crowdsec_reads_the_request_log(self):
        lines = [line.strip() for line in ACQUISITION.read_text().splitlines()]
        self.assertIn("- /var/log/caddy/access.log", lines)
