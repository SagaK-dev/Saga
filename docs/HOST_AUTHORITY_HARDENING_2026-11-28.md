# Host authority and evidence hardening

Base: PR #62, merged after its four hosted CI workflows succeeded.

Changes in this branch:
- Python basic io and CSV operations use descriptor-relative opens, directory
  creation, listing, removal and staged copies on supporting POSIX hosts.
  Capability root names are resolved at configuration time.
- Go Linux io and app filesystem operations use descriptor-relative operations;
  CLI capability grants are frozen at startup. The Go version remains 1.23.
- Python security.file_sha256 and security.tls_probe require explicit host
  grants. Existing Result return types are retained. Go file hashing uses the
  new descriptor-relative file opener.
- Strict CLI startup no longer trusts an environment marker. The child checks
  PID namespace init and no-new-privs and starts Python in isolated mode from
  the trusted package root. The strict untrusted resource profile minimizes
  inherited environment variables; explicitly allowed ordinary names and
  selected resource-policy settings are retained.
- Go external processes have a bounded pipe wait and ordinary Unix process
  group termination. Output overflow cancels the command.
- Current platform reports record checkout SHA and workflow run ID. Live
  receipts reject mismatched provenance and hash the exact source report.

Boundaries: descriptor-relative operations mitigate symlink substitution, not
  arbitrary privileged mounts, hard links or concurrent directory relocation.
  Go non-Linux and Python hosts without dir_fd retain portable path-based
  fallbacks. Database, media, plugin/FFI and other adapters still need separate
  confinement. The whole-program CLI does not provide a complete filesystem
  sandbox. Windows Job Objects and detached descendant cleanup remain open.
  No live hardware, AWS, WCET, independent audit or active ruleset is claimed.

Validation: new regressions must pass hosted CI before this branch is merged.
  Historical reports are not rewritten or presented as current evidence.
