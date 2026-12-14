#!/bin/bash
# SessionStart hook: install the locked dev environment into .venv.
# Runs in the cloud and on a developer machine alike. Synchronous on purpose:
# tests, lint and type check must work before the first prompt is handled.
set -euo pipefail

cd "${CLAUDE_PROJECT_DIR:-$(dirname "$0")/../..}"

if ! command -v uv >/dev/null; then
  echo "session-start: uv is not installed; see https://docs.astral.sh/uv/" >&2
  exit 1
fi

# Install only if a file that decides what gets installed has changed since
# the last successful install. The hash file lives inside .venv so it
# disappears together with the packages.
hashes=.venv/.session-start.sha256
if ! sha256sum --check --status "$hashes" 2>/dev/null; then
  rm -f "$hashes"
  uv sync --locked
  sha256sum .claude/hooks/session-start.sh pyproject.toml uv.lock > "$hashes"
fi

# Client: install only when node is available and the lock changed.
if command -v npm >/dev/null && [ -f client/package-lock.json ]; then
  client_hash=client/node_modules/.session-start.sha256
  if ! sha256sum --check --status "$client_hash" 2>/dev/null; then
    npm --prefix client ci --no-audit --no-fund
    sha256sum client/package.json client/package-lock.json > "$client_hash"
  fi
fi
