"""Guard the Linux/Python 3.13 clean-package-install dependency policy."""
import re
import tomllib
import unittest
from pathlib import Path

from packaging.requirements import Requirement
from packaging.utils import canonicalize_name

ROOT = Path(__file__).resolve().parents[1]
LOCK = ROOT / "requirements/python-build-py313-linux.lock"
ENTRY = re.compile(r"([a-z0-9][a-z0-9-]*)==([^ ]+) --hash=sha256:([0-9a-f]{64})")


class PythonPackagingLockTests(unittest.TestCase):
    def entries(self):
        entries = {}
        for line in LOCK.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            match = ENTRY.fullmatch(line)
            self.assertIsNotNone(match, line)
            name, version, digest = match.groups()
            name = canonicalize_name(name)
            self.assertNotIn(name, entries)
            self.assertNotEqual(digest, "0" * 64)
            entries[name] = version
        return entries

    def test_lock_has_exact_hashed_build_tools(self):
        entries = self.entries()
        self.assertEqual(set(entries), {
            "build", "packaging", "pip", "pyproject-hooks", "setuptools", "wheel"
        })
        metadata = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
        self.assertEqual(metadata["project"]["dependencies"], [],
                         "Runtime dependency changes require their own installation policy")
        for item in metadata["build-system"]["requires"]:
            req = Requirement(item)
            self.assertIn(canonicalize_name(req.name), entries)
            self.assertIn(entries[canonicalize_name(req.name)], req.specifier)

    def test_ci_does_not_re_resolve_build_tools(self):
        source = (ROOT / ".github/workflows/saga-ci.yml").read_text(encoding="utf-8")
        clean_install = source.split("  clean-package-install:", 1)[1]
        self.assertIn("python-build-py313-linux.lock", clean_install)
        self.assertGreaterEqual(clean_install.count("--require-hashes"), 3)
        self.assertGreaterEqual(clean_install.count("--no-index"), 4)
        self.assertGreaterEqual(clean_install.count("--only-binary=:all:"), 3)
        self.assertIn("build --no-isolation", clean_install)
        self.assertIn("--no-build-isolation --check-build-dependencies", clean_install)
        self.assertNotIn("pip install --upgrade pip build", clean_install)
