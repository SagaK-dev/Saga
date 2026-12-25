"""Guard the Linux x86_64/Python 3.13 core CI dependency lock."""
import re
from pathlib import Path
import tomllib
import unittest

from packaging.requirements import Requirement
from packaging.utils import canonicalize_name

ROOT = Path(__file__).resolve().parents[1]
BUILD_LOCK = ROOT / "requirements/python-build-py313-linux.lock"
CORE_LOCK = ROOT / "requirements/python-core-py313-linux-x86_64.lock"
ENTRY = re.compile(r"([a-z0-9][a-z0-9-]*)==([^ ]+) --hash=sha256:([0-9a-f]{64})")


def entries(path: Path, *, expected_include: str | None = None) -> dict[str, str]:
    """Read the fixed lock format; do not allow arbitrary pip options."""
    versions: dict[str, str] = {}
    seen_include = False
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        if expected_include and line == f"-r {expected_include}" and not seen_include and not versions:
            seen_include = True
            continue
        match = ENTRY.fullmatch(line)
        if match is None:
            raise ValueError(f"Invalid lock entry: {line}")
        name, version, digest = match.groups()
        if name != canonicalize_name(name) or name in versions or digest == "0" * 64:
            raise ValueError(f"Duplicate or invalid lock entry: {line}")
        versions[name] = version
    if expected_include and not seen_include:
        raise ValueError(f"Missing lock include: {expected_include}")
    return versions


class PythonCoreLockTests(unittest.TestCase):
    def test_core_lock_covers_declared_extras(self):
        build = entries(BUILD_LOCK)
        extra = entries(CORE_LOCK, expected_include=BUILD_LOCK.name)
        self.assertFalse(set(build) & set(extra), "Shared requirements belong to the build lock")
        self.assertEqual(set(extra), {
            "cffi", "cryptography", "iniconfig", "numpy", "opencv-contrib-python",
            "pillow", "pluggy", "pycparser", "pygments", "pytest", "websocket-client",
        })
        versions = {**build, **extra}
        metadata = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
        for profile in ("dev", "crypto", "media", "websocket"):
            for item in metadata["project"]["optional-dependencies"][profile]:
                req = Requirement(item)
                self.assertIn(canonicalize_name(req.name), versions, item)
                self.assertIn(versions[canonicalize_name(req.name)], req.specifier, item)

    def test_core_ci_installs_only_from_verified_wheels(self):
        source = (ROOT / ".github/workflows/saga-ci.yml").read_text(encoding="utf-8")
        core = source.split("  python-and-go:", 1)[1].split("  clean-package-install:", 1)[0]
        self.assertIn(CORE_LOCK.name, core)
        self.assertIn("python -m venv", core)
        self.assertGreaterEqual(core.count("--require-hashes"), 2)
        self.assertGreaterEqual(core.count("--only-binary=:all:"), 2)
        self.assertGreaterEqual(core.count("--no-index"), 2)
        self.assertIn("--no-build-isolation", core)
        self.assertIn("--check-build-dependencies -e '.[dev,crypto,media,websocket]'", core)
        self.assertIn("pip check", core)
        self.assertIn('>> "$GITHUB_PATH"', core)
