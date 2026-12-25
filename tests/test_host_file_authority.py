from __future__ import annotations

from pathlib import Path
import tempfile
import unittest

from saga import host_files
from saga.native import Capabilities, NativeFailure


@unittest.skipUnless(host_files.DESCRIPTOR_IO, "descriptor-relative host I/O")
class HostFileAuthorityTests(unittest.TestCase):
    def test_post_authorization_parent_symlink_is_rejected(self):
        with tempfile.TemporaryDirectory() as td:
            base = Path(td).resolve()
            root, outside = base / "allowed", base / "outside"
            root.mkdir()
            outside.mkdir()
            (root / "sub").mkdir()
            (outside / "data").write_text("outside")
            caps = Capabilities(read_roots=(root,), write_roots=(root,))
            target = caps.require_write(root / "sub" / "data")
            (root / "sub").rmdir()
            (root / "sub").symlink_to(outside, target_is_directory=True)
            with self.assertRaises(OSError):
                host_files.open_file(target, "w", create_parents=True)
            with self.assertRaises(OSError):
                host_files.open_file(target, "r")
            with self.assertRaises(OSError):
                host_files.list_names(target.parent)
            self.assertEqual((outside / "data").read_text(), "outside")

    def test_post_authorization_leaf_symlink_is_rejected(self):
        with tempfile.TemporaryDirectory() as td:
            base = Path(td).resolve()
            root = base / "allowed"
            root.mkdir()
            outside = base / "secret"
            outside.write_text("unchanged")
            target = Capabilities(write_roots=(root,)).require_write(root / "leaf")
            target.symlink_to(outside)
            with self.assertRaises(OSError):
                host_files.open_file(target, "w")
            self.assertFalse(host_files.exists(target))
            host_files.remove(target)
            self.assertEqual(outside.read_text(), "unchanged")

    def test_grant_symlink_is_not_re_resolved(self):
        with tempfile.TemporaryDirectory() as td:
            base = Path(td).resolve()
            root, outside = base / "allowed", base / "outside"
            root.mkdir()
            outside.mkdir()
            grant = base / "grant"
            grant.symlink_to(root, target_is_directory=True)
            caps = Capabilities(read_roots=(grant,))
            grant.unlink()
            grant.symlink_to(outside, target_is_directory=True)
            with self.assertRaises(NativeFailure):
                caps.require_read(grant / "data")
