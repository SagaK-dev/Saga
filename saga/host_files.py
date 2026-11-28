"""Descriptor-relative basic file I/O.

Callers must authorize and canonicalize paths before entering this module.
On systems supporting dir_fd and O_NOFOLLOW, reopen each canonical component
without following a symlink. Other hosts retain the portable path fallback.
This protects against symlink substitution, not arbitrary host filesystem
mutation (for example privileged mounts, hard links or directory relocation).
"""
from __future__ import annotations

from contextlib import contextmanager
import os
from pathlib import Path
import secrets
import stat
import tempfile


DESCRIPTOR_IO = (
    hasattr(os, "O_NOFOLLOW") and hasattr(os, "O_DIRECTORY")
    and all(op in os.supports_dir_fd for op in
            (os.open, os.mkdir, os.stat, os.unlink, os.rmdir, os.rename))
    and os.listdir in os.supports_fd
)


@contextmanager
def _directory(path: Path, *, create: bool = False):
    if not path.is_absolute() or ".." in path.parts:
        raise ValueError("canonical absolute path required")
    flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
    fd = os.open(path.anchor, flags)
    try:
        for component in path.parts[1:]:
            if create:
                try:
                    os.mkdir(component, dir_fd=fd)
                except FileExistsError:
                    pass
            child = os.open(component, flags, dir_fd=fd)
            os.close(fd)
            fd = child
        yield fd
    finally:
        os.close(fd)


def open_file(path: Path, mode: str = "r", *, create_parents: bool = False, **kwargs):
    if not DESCRIPTOR_IO:
        if create_parents:
            path.parent.mkdir(parents=True, exist_ok=True)
        return path.open(mode, **kwargs)
    with _directory(path.parent, create=create_parents) as fd:
        def opener(_name, flags):
            return os.open(path.name or ".", flags | os.O_NOFOLLOW, 0o666, dir_fd=fd)
        return open(path, mode, opener=opener, **kwargs)


def mkdir(path: Path) -> None:
    if not DESCRIPTOR_IO:
        path.mkdir(parents=True, exist_ok=True)
        return
    with _directory(path, create=True):
        pass


def list_names(path: Path) -> tuple[str, ...]:
    if not DESCRIPTOR_IO:
        return tuple(sorted(child.name for child in path.iterdir()))
    with _directory(path) as fd:
        return tuple(sorted(os.listdir(fd)))


def exists(path: Path) -> bool:
    if not DESCRIPTOR_IO:
        return path.exists()
    try:
        with _directory(path.parent) as fd:
            info = os.stat(path.name or ".", dir_fd=fd, follow_symlinks=False)
            return not stat.S_ISLNK(info.st_mode)
    except (FileNotFoundError, NotADirectoryError):
        return False


def remove(path: Path) -> None:
    if not DESCRIPTOR_IO:
        if path.is_dir():
            path.rmdir()
        else:
            path.unlink(missing_ok=True)
        return
    if not path.name:
        raise PermissionError("cannot remove a filesystem root")
    try:
        with _directory(path.parent) as fd:
            info = os.stat(path.name, dir_fd=fd, follow_symlinks=False)
            if stat.S_ISDIR(info.st_mode):
                os.rmdir(path.name, dir_fd=fd)
            else:
                # unlink does not follow a symlink substituted after stat.
                os.unlink(path.name, dir_fd=fd)
    except FileNotFoundError:
        pass


def _copy_stream(source, destination) -> None:
    while chunk := source.read(64 << 10):
        destination.write(chunk)


def copy_file(src: Path, dst: Path) -> None:
    if src == dst:
        return
    if not DESCRIPTOR_IO:
        staged = None
        try:
            dst.parent.mkdir(parents=True, exist_ok=True)
            with open_file(src, "rb") as source, tempfile.NamedTemporaryFile(
                mode="wb", dir=dst.parent, prefix=f".{dst.name}.copy-", delete=False
            ) as destination:
                staged = Path(destination.name)
                _copy_stream(source, destination)
            os.replace(staged, dst)
        finally:
            if staged is not None:
                staged.unlink(missing_ok=True)
        return
    with open_file(src, "rb") as source, _directory(dst.parent, create=True) as fd:
        # Reserve a unique leaf exclusively in the already opened directory.
        name = f".{dst.name}.copy-{secrets.token_hex(16)}"
        raw = os.open(name, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW,
                      0o600, dir_fd=fd)
        try:
            with os.fdopen(raw, "wb") as destination:
                _copy_stream(source, destination)
            os.replace(name, dst.name, src_dir_fd=fd, dst_dir_fd=fd)
        finally:
            try:
                os.unlink(name, dir_fd=fd)
            except FileNotFoundError:
                pass
