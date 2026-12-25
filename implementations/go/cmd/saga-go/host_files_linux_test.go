//go:build linux

package main

import (
	"os"
	"path/filepath"
	"testing"
)

func TestDescriptorFileOperationsRejectSubstitution(t *testing.T) {
	base := t.TempDir()
	root := filepath.Join(base, "allowed")
	outside := filepath.Join(base, "outside")
	for _, p := range []string{root, outside, filepath.Join(root, "sub")} {
		if err := os.Mkdir(p, 0700); err != nil { t.Fatal(err) }
	}
	secret := filepath.Join(outside, "data")
	if err := os.WriteFile(secret, []byte("outside"), 0600); err != nil { t.Fatal(err) }
	i := NewInterpreter(NewChecker(), nil)
	if err := i.freezeHostRoots([]string{root}, []string{root}, nil); err != nil { t.Fatal(err) }
	path, err := i.authorizedHostPath(filepath.Join(root, "sub", "data"), i.WriteRoots, "--allow-write")
	if err != nil { t.Fatal(err) }
	if err := os.Remove(filepath.Dir(path)); err != nil { t.Fatal(err) }
	if err := os.Symlink(outside, filepath.Dir(path)); err != nil { t.Fatal(err) }
	if err := hostWriteFileCanonical(path, []byte("changed")); err == nil { t.Fatal("write followed substituted directory") }
	if f, err := hostOpenCanonical(path, os.O_RDONLY, 0, false); err == nil {
		f.Close(); t.Fatal("read followed substituted directory")
	}
	if err := hostRemoveCanonical(path); err == nil { t.Fatal("remove followed substituted directory") }
	got, err := os.ReadFile(secret)
	if err != nil || string(got) != "outside" { t.Fatalf("outside data changed: %q, %v", got, err) }
}

func TestFrozenHostGrantDoesNotFollowNewSymlink(t *testing.T) {
	base := t.TempDir()
	root := filepath.Join(base, "allowed")
	outside := filepath.Join(base, "outside")
	for _, p := range []string{root, outside} {
		if err := os.Mkdir(p, 0700); err != nil { t.Fatal(err) }
	}
	grant := filepath.Join(base, "grant")
	if err := os.Symlink(root, grant); err != nil { t.Fatal(err) }
	i := NewInterpreter(NewChecker(), nil)
	if err := i.freezeHostRoots([]string{grant}, nil, nil); err != nil { t.Fatal(err) }
	if err := os.Remove(grant); err != nil { t.Fatal(err) }
	if err := os.Symlink(outside, grant); err != nil { t.Fatal(err) }
	if _, err := i.authorizedHostPath(filepath.Join(grant, "secret"), i.ReadRoots, "--allow-read"); err == nil {
		t.Fatal("grant followed changed symlink")
	}
}
