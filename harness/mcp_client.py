"""
Real Subprocess Stdio MCP Client for YAANL Toolchain Control Plane.
Spawns `mcp/run_mcp_server.sh` over stdin/stdout pipes and speaks JSON-RPC 2.0 / MCP 2024-11-05.
Zero external dependencies (Python 3.12 stdlib).
Status: PROTOTYPE (subject to rewrite).
"""

from __future__ import annotations

import json
import subprocess
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_LAUNCHER = REPO_ROOT / "mcp" / "run_mcp_server.sh"


class MCPClientError(Exception):
    pass


class StdioMCPClient:
    """Context-managed stdio MCP client communicating with a live YAANL MCP Server subprocess."""

    def __init__(self, command: list[str] | None = None, cwd: Path | None = None) -> None:
        self.command = command or ["bash", str(DEFAULT_LAUNCHER)]
        self.cwd = cwd or REPO_ROOT
        self._proc: subprocess.Popen[str] | None = None
        self._next_id = 0
        self.server_info: dict[str, Any] = {}
        self.tool_call_log: list[dict[str, Any]] = []

    def __enter__(self) -> StdioMCPClient:
        self.start()
        return self

    def __exit__(self, exc_type: Any, exc: Any, tb: Any) -> None:
        self.close()

    def start(self) -> None:
        self._proc = subprocess.Popen(
            self.command,
            cwd=str(self.cwd),
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            bufsize=1,
        )
        init_res = self._request(
            "initialize",
            {
                "protocolVersion": "2024-11-05",
                "capabilities": {},
                "clientInfo": {"name": "yaanl-team-harness", "version": "0.1.0"},
            },
        )
        self.server_info = init_res.get("serverInfo", {})
        self._notify("notifications/initialized", {})

    def close(self) -> None:
        if self._proc is None:
            return
        try:
            if self._proc.stdin:
                self._proc.stdin.close()
            self._proc.wait(timeout=5)
        except Exception:
            self._proc.kill()
        finally:
            self._proc = None

    def _notify(self, method: str, params: dict[str, Any]) -> None:
        assert self._proc is not None and self._proc.stdin is not None
        msg = {"jsonrpc": "2.0", "method": method, "params": params}
        self._proc.stdin.write(json.dumps(msg, ensure_ascii=False) + "\n")
        self._proc.stdin.flush()

    def _request(self, method: str, params: dict[str, Any]) -> dict[str, Any]:
        assert self._proc is not None and self._proc.stdin is not None and self._proc.stdout is not None
        self._next_id += 1
        req_id = self._next_id
        msg = {"jsonrpc": "2.0", "id": req_id, "method": method, "params": params}
        self._proc.stdin.write(json.dumps(msg, ensure_ascii=False) + "\n")
        self._proc.stdin.flush()

        line = self._proc.stdout.readline()
        if not line:
            stderr = self._proc.stderr.read() if self._proc.stderr else ""
            raise MCPClientError(f"MCP server closed stdout unexpectedly. stderr={stderr!r}")
        resp = json.loads(line)
        if "error" in resp:
            raise MCPClientError(f"MCP error {resp['error'].get('code')}: {resp['error'].get('message')}")
        return resp["result"]

    def list_tools(self) -> list[dict[str, Any]]:
        return self._request("tools/list", {})["tools"]

    def list_resources(self) -> list[dict[str, Any]]:
        return self._request("resources/list", {})["resources"]

    def read_resource(self, uri: str) -> str:
        res = self._request("resources/read", {"uri": uri})
        return res["contents"][0]["text"]

    def call_tool(self, name: str, arguments: dict[str, Any]) -> tuple[dict[str, Any], bool]:
        res = self._request("tools/call", {"name": name, "arguments": arguments})
        text = res["content"][0]["text"]
        payload = json.loads(text)
        is_err = bool(res.get("isError", False))
        self.tool_call_log.append({"tool": name, "is_error": is_err, "status": payload.get("status")})
        return payload, is_err
