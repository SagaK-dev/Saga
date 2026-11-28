# Audit hardening (2026-11-28)

This change preserves unlimited execution in the default language profile. A
finite step limit is shared by interpreter forks, source modules and spawned
CPU workers. CPU worker count is bounded by the host CPU count for that profile.
This is step accounting, not a wall-clock or memory guarantee; external
isolation and process budgets remain necessary for untrusted code.

POSIX subprocess termination covers ordinary descendants in the launched process
group on timeout or overflow, and inherited output pipes cannot silently yield
partial success. Detached process groups and Windows Job Objects remain separate work.

Vulkan qualification records device type and identifiers from the driver.
A virtual, CPU or unknown device cannot be classified as a physical GPU based
solely on a device name. Driver properties are not independent physical
attestation; operator inspection and Issue #57 remain necessary.

Normal CI adds Go's race detector. New tests must pass before merging.

Still outstanding: active main ruleset (#45), real hardware and WCET (#57),
AWS OIDC (#58), atomic filesystem authority across all adapters, complete
OS-level sandboxing, network destination policy, dependency locking and
independent review. No hardware, cloud, or independent security pass is claimed.
