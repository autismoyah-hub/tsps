#!/usr/bin/env bash
set -euo pipefail
FORGE_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
if [[ -n "${OSRS_ADAPTER_PYTHON:-}" && -x "${OSRS_ADAPTER_PYTHON}" ]]; then
    exec "${OSRS_ADAPTER_PYTHON}" -B "${FORGE_DIR}/mcp/server.py" "$@"
elif [[ -x "${FORGE_DIR}/.venv/bin/python" ]]; then
    exec "${FORGE_DIR}/.venv/bin/python" -B "${FORGE_DIR}/mcp/server.py" "$@"
else
    exec python3 -B "${FORGE_DIR}/mcp/server.py" "$@"
fi
