//go:build linux || darwin || freebsd || openbsd || netbsd || dragonfly

package main

import (
	"errors"
	"os"
	"os/exec"
	"syscall"
)

func configureHostProcessTree(cmd *exec.Cmd) {
	cmd.SysProcAttr = &syscall.SysProcAttr{Setpgid: true}
	cmd.Cancel = func() error { return terminateHostProcessTree(cmd) }
}

func terminateHostProcessTree(cmd *exec.Cmd) error {
	if cmd.Process == nil { return os.ErrProcessDone }
	err := syscall.Kill(-cmd.Process.Pid, syscall.SIGKILL)
	if errors.Is(err, syscall.ESRCH) { return os.ErrProcessDone }
	return err
}
