#!/usr/bin/env bash
set -euo pipefail
REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
export PYTHONPATH="${REPO_ROOT}/prototype/core:${REPO_ROOT}/prototype/compiler:${REPO_ROOT}/prototype/stdlib:${REPO_ROOT}/prototype/interface:${PYTHONPATH:-}"
exec python3 -m yaanl_interface.mcp_server
