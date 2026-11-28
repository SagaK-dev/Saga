//go:build linux

package main

import (
	"fmt"
	"os"
	"path/filepath"
	"strings"
	"syscall"
	"unsafe"
)

// Walk a canonical absolute path without following substituted symlinks.
// This is a path-based grant, not a filesystem/container sandbox.
func hostDirFD(path string, create bool) (int, error) {
	if !filepath.IsAbs(path) || filepath.Clean(path) != path {
		return -1, fmt.Errorf("canonical absolute host path required: %s", path)
	}
	flags := syscall.O_RDONLY | syscall.O_DIRECTORY | syscall.O_NOFOLLOW | syscall.O_CLOEXEC
	fd, err := syscall.Open("/", flags, 0)
	if err != nil { return -1, err }
	for _, part := range strings.Split(strings.TrimPrefix(path, "/"), "/") {
		if part == "" { continue }
		next, err := syscall.Openat(fd, part, flags, 0)
		if create && err == syscall.ENOENT {
			err = syscall.Mkdirat(fd, part, 0755)
			if err == nil || err == syscall.EEXIST {
				next, err = syscall.Openat(fd, part, flags, 0)
			}
		}
		syscall.Close(fd)
		if err != nil { return -1, &os.PathError{Op:"openat directory", Path:path, Err:err} }
		fd = next
	}
	return fd, nil
}

func hostOpenCanonical(path string, flags int, perm os.FileMode, parents bool) (*os.File, error) {
	fd, err := hostDirFD(filepath.Dir(path), parents)
	if err != nil { return nil, err }
	defer syscall.Close(fd)
	leaf := filepath.Base(path)
	if path == "/" { leaf = "." }
	file, err := syscall.Openat(fd, leaf, flags|syscall.O_NOFOLLOW|syscall.O_CLOEXEC, uint32(perm.Perm()))
	if err != nil { return nil, &os.PathError{Op:"openat", Path:path, Err:err} }
	return os.NewFile(uintptr(file), path), nil
}

func hostMkdirAllCanonical(path string) error {
	fd, err := hostDirFD(path, true)
	if err == nil { syscall.Close(fd) }
	return err
}

func hostStatCanonical(path string) (os.FileInfo, error) {
	const oPath = 0x200000 // Linux O_PATH: metadata only, no file read permission needed.
	f, err := hostOpenCanonical(path, oPath, 0, false)
	if err != nil { return nil, err }
	defer f.Close()
	info, err := f.Stat()
	if err == nil && info.Mode()&os.ModeSymlink != 0 {
		return nil, &os.PathError{Op:"stat", Path:path, Err:syscall.ELOOP}
	}
	return info, err
}

func hostRemoveCanonical(path string) error {
	if path == "/" { return &os.PathError{Op:"remove", Path:path, Err:syscall.EPERM} }
	fd, err := hostDirFD(filepath.Dir(path), false)
	if err != nil { return err }
	defer syscall.Close(fd)
	leaf := filepath.Base(path)
	err = syscall.Unlinkat(fd, leaf)
	if err == syscall.EISDIR || err == syscall.EPERM {
		ptr, e := syscall.BytePtrFromString(leaf)
		if e != nil { return e }
		const atRemovedir = 0x200
		_, _, errno := syscall.Syscall(syscall.SYS_UNLINKAT, uintptr(fd), uintptr(unsafe.Pointer(ptr)), atRemovedir)
		if errno == 0 { return nil }
		err = errno
	}
	if err != nil { return &os.PathError{Op:"unlinkat", Path:path, Err:err} }
	return nil
}

func hostRenameCanonical(from, to string) error {
	if from == "/" || to == "/" { return syscall.EPERM }
	src, err := hostDirFD(filepath.Dir(from), false)
	if err != nil { return err }
	defer syscall.Close(src)
	dst, err := hostDirFD(filepath.Dir(to), false)
	if err != nil { return err }
	defer syscall.Close(dst)
	return syscall.Renameat(src, filepath.Base(from), dst, filepath.Base(to))
}
