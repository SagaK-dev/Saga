"""Check the declared MIT license is carried into both Python distributions."""
from email import message_from_bytes
from pathlib import Path
import tarfile
import tempfile
import unittest
import zipfile

import build
from packaging.version import Version

ROOT = Path(__file__).resolve().parents[1]


class PythonPackageMetadataTests(unittest.TestCase):
    def check_metadata(self, raw: bytes):
        metadata = message_from_bytes(raw)
        self.assertGreaterEqual(Version(metadata["Metadata-Version"]), Version("2.4"))
        self.assertEqual(metadata["License-Expression"], "MIT")
        self.assertEqual(metadata.get_all("License-File"), ["LICENSE"])
        self.assertFalse(any(
            value.startswith("License ::")
            for value in metadata.get_all("Classifier", [])
        ))

    def test_wheel_and_sdist_carry_spdx_metadata_and_license(self):
        # Build through the same PEP 517 backend used by python -m build.
        # No dependency installation is performed by ProjectBuilder.
        builder = build.ProjectBuilder(ROOT)
        license_bytes = (ROOT / "LICENSE").read_bytes()
        with tempfile.TemporaryDirectory() as directory:
            wheel = builder.build("wheel", directory)
            with zipfile.ZipFile(wheel) as archive:
                metadata_names = [n for n in archive.namelist() if n.endswith(".dist-info/METADATA")]
                self.assertEqual(len(metadata_names), 1)
                metadata_name = metadata_names[0]
                self.check_metadata(archive.read(metadata_name))
                license_name = metadata_name.rsplit("/", 1)[0] + "/licenses/LICENSE"
                self.assertEqual(archive.read(license_name), license_bytes)

            sdist = builder.build("sdist", directory)
            with tarfile.open(sdist, "r:gz") as archive:
                metadata_names = [
                    n for n in archive.getnames()
                    if n.count("/") == 1 and n.endswith("/PKG-INFO")
                ]
                self.assertEqual(len(metadata_names), 1)
                metadata_name = metadata_names[0]
                metadata_file = archive.extractfile(metadata_name)
                self.assertIsNotNone(metadata_file)
                with metadata_file:
                    self.check_metadata(metadata_file.read())
                license_file = archive.extractfile(metadata_name.rsplit("/", 1)[0] + "/LICENSE")
                self.assertIsNotNone(license_file)
                with license_file:
                    self.assertEqual(license_file.read(), license_bytes)
