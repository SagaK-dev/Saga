# Linux / CPython 3.13 core CI dependency lock

The x86_64 Ubuntu core CI profile installs the hash-locked build tools from
[python-build-py313-linux.lock](../requirements/python-build-py313-linux.lock)
and the eleven additional wheels listed in
[python-core-py313-linux-x86_64.lock](../requirements/python-core-py313-linux-x86_64.lock).
These are the exact versions and wheel filenames observed in successful PR #65
core CI run [51769526113](https://github.com/SagaK-dev/Saga/actions/runs/51769526113),
with hashes computed from corresponding PyPI binary wheels on 2026-12-25.

The job creates an isolated environment, resolves only the reviewed versions
from PyPI with hashes, installs them from the verified wheelhouse offline, and
installs Saga itself in editable mode without a second build dependency resolver.
The build lock is the single source for shared tools. The environment is added
to PATH for later CI steps. Installed package versions and pip's dependency check
are recorded in the job log.

## Local replay (Linux x86_64, CPython 3.13)

Use a fresh environment with an available pip bootstrap. From repository root:

```sh
python3.13 -m venv .venv
. .venv/bin/activate
wheelhouse="$(mktemp -d)"
lock=requirements/python-core-py313-linux-x86_64.lock
python -m pip --isolated download --index-url https://pypi.org/simple \\
  --require-hashes --only-binary=:all: --dest "$wheelhouse" -r "$lock"
python -m pip --isolated install --no-index --find-links "$wheelhouse" \\
  --require-hashes --only-binary=:all: --force-reinstall -r "$lock"
python -m pip --isolated install --no-index --no-build-isolation \\
  --check-build-dependencies -e '.[dev,crypto,media,websocket]'
python -m pip check
python -m unittest discover -s tests -p test_python_core_lock.py
```

The eleven extra entries must not duplicate the shared build lock. Changes to
core extras, their upstream metadata, wheel versions and hashes must be reviewed
together. Re-resolve on the scoped target, replay from fresh wheels, and rerun the
full core CI. Do not relax verification to resolve a mismatched file.

Other OS/architectures and optional profiles (game, cloud, IoT, big data,
mobile and live qualification) remain independent follow-up work. The lock does
not lock the interpreter, initial pip bootstrap, Go/compiler/OS components,
isolate the operating-system network, attest binary provenance, produce a
release SBOM, or constitute a vulnerability scan.
