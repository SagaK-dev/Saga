"""Require immutable upstream action references and non-persistent checkout tokens."""
from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]


class WorkflowSupplyChainTests(unittest.TestCase):
    def test_all_external_actions_are_pinned(self):
        paths = sorted((ROOT / ".github/workflows").glob("*.yml"))
        self.assertTrue(paths)
        for path in paths:
            source = path.read_text(encoding="utf-8")
            for match in re.finditer(r"(?m)^\s*(?:- )?uses:\s*(\S+)", source):
                action = match.group(1)
                if action.startswith("./"):
                    continue
                with self.subTest(workflow=path.name, action=action):
                    self.assertRegex(action, r"^[^@]+@[0-9a-f]{40}$")

    def test_checkout_credentials_are_not_persisted(self):
        for path in sorted((ROOT / ".github/workflows").glob("*.yml")):
            source = path.read_text(encoding="utf-8")
            for match in re.finditer(r"(?m)^ *(?:- )?uses: actions/checkout@[^\n]+", source):
                with self.subTest(workflow=path.name):
                    self.assertRegex(source[match.end():],
                                     r"^\n +with:\n +persist-credentials: false\b")

    def test_live_registry_uses_main_guard_and_removes_key(self):
        source = (ROOT / ".github/workflows/saga-registry-live.yml").read_text(encoding="utf-8")
        self.assertLess(source.index("Require approved main branch"), source.index("Materialize qualification signing key"))
        self.assertIn("refs/heads/main", source)
        self.assertIn("Remove temporary qualification signing key\n        if: always()", source)
