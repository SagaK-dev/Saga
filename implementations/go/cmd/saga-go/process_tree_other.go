//go:build !linux && !darwin && !freebsd && !openbsd && !netbsd && !dragonfly

package main

import (
	"os"
	"os/exec"
)

// WaitDelay is still enforced by the caller. Full descendant termination
// requires platform-specific job/process-tree support not yet implemented.
func configureHostProcessTree(cmd *exec.Cmd) {}
func terminateHostProcessTree(cmd *exec.Cmd) error {
	if cmd.Process == nil { return os.ErrProcessDone }
	return cmd.Process.Kill()
}
