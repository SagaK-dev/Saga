#!/usr/bin/env bash
set -euo pipefail
# A fresh environment whose third-party wheels are hash-verified before installation.
root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
work="$(mktemp -d "${RUNNER_TEMP:-/tmp}/saga-cloud.XXXXXX")"
python -m venv "$work/env"
py="$work/env/bin/python"
lock="$root/requirements/python-cloud-py313-linux-x86_64.lock"
"$py" -m pip --isolated download --index-url https://pypi.org/simple \
  --require-hashes --only-binary=:all: --dest "$work/wheels" -r "$lock"
"$py" -m pip --isolated install --no-index --find-links "$work/wheels" \
  --require-hashes --only-binary=:all: --force-reinstall -r "$lock"
"$py" -m pip --isolated install --no-index --no-build-isolation \
  --check-build-dependencies -e "$root[dev,cloud]"
"$py" -m pip check
"$py" -m pip list --format=freeze
if [[ -n "${GITHUB_PATH:-}" ]]; then
  printf '%s\n' "$work/env/bin" >> "$GITHUB_PATH"
fi
