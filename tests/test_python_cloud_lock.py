"""Regression policy for the separately locked dev/cloud CI profile."""
from pathlib import Path
import tomllib
import unittest
from packaging.requirements import Requirement
from packaging.utils import canonicalize_name
from test_python_core_lock import entries, BUILD_LOCK, CORE_LOCK

ROOT = Path(__file__).resolve().parents[1]
LOCK = ROOT / "requirements/python-cloud-py313-linux-x86_64.lock"

class CloudLockTests(unittest.TestCase):
    def test_cloud_lock_covers_extras_and_shared_entries(self):
        build = entries(BUILD_LOCK)
        cloud = entries(LOCK, expected_include=BUILD_LOCK.name)
        self.assertFalse(set(build) & set(cloud))
        self.assertEqual(set(cloud), {
            "boto3", "botocore", "iniconfig", "jmespath", "pluggy", "pygments",
            "pytest", "python-dateutil", "s3transfer", "tzdata", "urllib3",
        })
        core = set(CORE_LOCK.read_text().splitlines())
        for line in LOCK.read_text().splitlines():
            if line.split("==")[0] in {"iniconfig", "pluggy", "pygments", "pytest"}:
                self.assertIn(line, core)
        versions = {**build, **cloud}
        metadata = tomllib.loads((ROOT / "pyproject.toml").read_text())
        for profile in ("dev", "cloud"):
            for item in metadata["project"]["optional-dependencies"][profile]:
                req = Requirement(item)
                self.assertIn(canonicalize_name(req.name), versions)
                self.assertIn(versions[canonicalize_name(req.name)], req.specifier)

    def test_workflow_uses_locked_install_before_role_configuration(self):
        config = (ROOT / ".github/workflows/saga-platform-qualification.yml").read_text()
        live = config.split("  aws-live:", 1)[1]
        self.assertLess(live.index("bash tools/install_locked_cloud_ci.sh"),
                        live.index("uses: aws-actions/configure-aws-credentials@"))
        self.assertNotIn("pip install", live)
        check = config.split("  cloud-dependency-lock:", 1)[1].split("  aws-live:", 1)[0]
        self.assertIn("bash tools/install_locked_cloud_ci.sh", check)
        self.assertNotIn("id-token: write", check)
        self.assertNotIn("configure-aws-credentials", check)
        script = (ROOT / "tools/install_locked_cloud_ci.sh").read_text()
        self.assertGreaterEqual(script.count("--require-hashes"), 2)
        self.assertGreaterEqual(script.count("--only-binary=:all:"), 2)
        self.assertGreaterEqual(script.count("--no-index"), 2)
        self.assertIn("--no-build-isolation", script)
        self.assertIn("pip check", script)
