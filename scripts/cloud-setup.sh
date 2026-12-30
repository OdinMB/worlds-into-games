#!/usr/bin/env bash
# Setup script for a Claude cloud environment (Linux): installs the server into server/venv and
# the client's dependencies, from the lock files, as CLAUDE.md's install line does on Windows.
# Run it from anywhere in the repository: bash scripts/cloud-setup.sh
#
# Python: the server needs Python 3.12 or newer (server/pyproject.toml, requires-python >= 3.12);
# .python-version pins 3.12.16, which Render uses too. Node: .node-version pins 22.23.4.
#
# It reads no .env file and needs no key: tests, lint, type checks and the bake-off's dry run work
# without one. Paid bake-off runs stay on the owner's machine.
#
# Safe to run again: the venv is created only when missing, and both installs are idempotent.
set -euo pipefail

cd "$(dirname "$0")/.."

if ! python3 -c 'import sys; sys.exit(0 if sys.version_info >= (3, 12) else 1)'; then
  echo "cloud-setup: Python 3.12 or newer is needed (server/pyproject.toml); found $(python3 --version)" >&2
  exit 1
fi

if [ ! -x server/venv/bin/python ]; then
  python3 -m venv server/venv
fi

server/venv/bin/pip install -r server/requirements-dev.txt
server/venv/bin/pip install --no-deps -e server

# `npm run client:install` runs `npm install` inside client/, which may rewrite the lock (never
# `npm --prefix client install`: npm 10 on Windows then adds this repository to the client's own
# dependencies); a clean install from the lock is `npm --prefix client ci` (.context/development.md).
npm --prefix client ci
