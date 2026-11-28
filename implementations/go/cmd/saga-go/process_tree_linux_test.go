//go:build linux

package main

import (
	"os/exec"
	"testing"
	"time"
)

func TestHostedProcessRejectsInheritedOutputPipe(t *testing.T) {
	sh, err := exec.LookPath("sh")
	if err != nil { t.Skip("shell not available") }
	start := time.Now()
	_, err, _, _ = runBoundedProcess([]string{sh, "-c", "sleep 30 &"}, "", 5*time.Second)
	if err == nil { t.Fatal("incomplete descendant output reported as success") }
	if time.Since(start) > 8*time.Second { t.Fatal("output pipes exceeded bounded wait") }
}
