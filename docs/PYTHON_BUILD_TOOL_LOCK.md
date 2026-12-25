# Python packaging dependency lock (Linux, CPython 3.13)

The `clean-package-install` CI job uses
[`requirements/python-build-py313-linux.lock`](../requirements/python-build-py313-linux.lock).
All six entries are exact versions and SHA-256 hashes of the actual PyPI wheels.
The job fetches those wheels from PyPI, installs them from its local wheelhouse
with `--no-index --require-hashes`, checks installed dependencies, builds without
a second isolated resolver, and installs the wheel and source distribution
without resolving arbitrary dependency versions.

## Reproduce

Use a fresh Linux Python 3.13 virtual environment with an available pip bootstrap;
the bootstrap is supplied by the interpreter or CI before the lock is applied.

```sh
python3.13 -m venv .venv
. .venv/bin/activate
wheelhouse="$(mktemp -d)"
python -m pip --isolated download --index-url https://pypi.org/simple \\
  --require-hashes --only-binary=:all: --dest "$wheelhouse" \\
  -r requirements/python-build-py313-linux.lock
python -m pip --isolated install --no-index --find-links "$wheelhouse" \\
  --require-hashes --only-binary=:all: --force-reinstall \\
  -r requirements/python-build-py313-linux.lock
python -m pip check
PIP_NO_INDEX=1 python -m build --no-isolation
python -m unittest discover -s tests -p test_python_packaging_lock.py
```

The wheelhouse may be reused offline. Do not reuse unreviewed hashes or relax
verification in response to a mismatch. To update it, start with a clean Python
3.13 Linux environment, resolve only the declared build tools, inspect the
resolved dependency graph and the upstream wheel metadata, download binary
wheels, and record exact versions and SHA-256 values. Review changes to
`pyproject.toml`'s build-system requirement alongside the lock. Rerun the clean
wheel and source-distribution installation job.

## Boundaries

This lock is deliberately scoped to Linux/Python 3.13 clean packaging, not all
optional runtime extras or all CI jobs. It does not lock the initial interpreter,
OS packages, or initial pip bootstrap; it is not a vulnerability audit, SBOM,
artifact-signing procedure, full network sandbox, or proof of byte-identical
build outputs. A later change may add separate locks for development and
platform-specific optional dependencies. Existing frozen release evidence is
unchanged.
