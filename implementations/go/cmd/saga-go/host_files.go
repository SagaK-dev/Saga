package main

import (
	"os"
	"sort"
)

func hostWriteFileCanonical(path string, data []byte) error {
	f, err := hostOpenCanonical(path, os.O_WRONLY|os.O_CREATE|os.O_TRUNC, 0644, true)
	if err != nil { return err }
	_, err = f.Write(data)
	closeErr := f.Close()
	if err != nil { return err }
	return closeErr
}

func hostReadDirCanonical(path string) ([]os.DirEntry, error) {
	f, err := hostOpenCanonical(path, os.O_RDONLY, 0, false)
	if err != nil { return nil, err }
	defer f.Close()
	entries, err := f.ReadDir(-1)
	if err != nil { return nil, err }
	sort.Slice(entries, func(i, j int) bool { return entries[i].Name() < entries[j].Name() })
	return entries, nil
}
