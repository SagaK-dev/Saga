//go:build !linux

package main

import (
	"os"
	"path/filepath"
)

// Portable fallback; descriptor-relative confinement is currently Linux-only.
func hostOpenCanonical(path string, flags int, perm os.FileMode, parents bool) (*os.File, error) {
	if parents {
		if err := os.MkdirAll(filepath.Dir(path), 0755); err != nil { return nil, err }
	}
	return os.OpenFile(path, flags, perm)
}
func hostMkdirAllCanonical(path string) error { return os.MkdirAll(path, 0755) }
func hostStatCanonical(path string) (os.FileInfo, error) { return os.Stat(path) }
func hostRemoveCanonical(path string) error { return os.Remove(path) }
func hostRenameCanonical(from, to string) error { return os.Rename(from, to) }
