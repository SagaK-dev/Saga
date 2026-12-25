# CI supply-chain hardening

Every external action in the seven current workflows is pinned to the commit
referenced by its original upstream major tag at the time of this change.
Annotated tags were peeled to commits. This is not a major-version upgrade or
an independent audit of upstream action code.

| Original reference | Resolved commit |
| --- | --- |
| `actions/checkout@v6` | `d23441a48e516b6c34aea4fa41551a30e30af803` |
| `actions/checkout@v4` | `11d5960a326750d5838078e36cf38b85af677262` |
| `actions/setup-python@v6` | `ece7cb06caefa5fff74198d8649806c4678c61a1` |
| `actions/setup-python@v5` | `a26af69be951a213d495a4c3e4e4022e16d87065` |
| `actions/setup-go@v7` | `d8cbb8045d7f43706b9177cceb36c1f91a6644d5` |
| `actions/setup-java@v5` | `b6effb05e454b25005698d916606bdc6ffcbf961` |
| `actions/upload-artifact@v4` | `ea165f8d65b6e75b540449e92b4886f43607fa02` |
| `android-actions/setup-android@v3` | `9fc6c4e9069bf8d3d10b2204b1fb8f6ef7065407` |
| `gradle/actions/setup-gradle@v4` | `ed408507eac070d1f99cc633dbcf757c94c7933a` |
| `aws-actions/configure-aws-credentials@v4` | `7474bc4690e29a8392af63c5b98e7449536d5c3a` |

Resolution used the official GitHub Git refs and Git tags API on 2026-11-28.
The Gradle action uses the commit of the gradle/actions repository for its
setup-gradle subdirectory.

All checkout steps disable persistent Git credentials. The live registry
qualification additionally fails for non-main refs and removes the temporary
signing key on success or failure. Configure the protected GitHub environment
and main ruleset outside this repository: a workflow guard is not a substitute
for server-side deployment branch restrictions.

Dependabot proposes weekly GitHub Actions update PRs; updates still need human
review and passing CI. The regression suite rejects unpinned external actions.

Remaining: Python dependency and build-tool lock files, OS package provenance,
SBOM, vulnerability scans, signing/attestation and independent review.
No dependency CVE audit or credential-bearing live execution is claimed.
