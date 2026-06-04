"""MCP client for the local inventory server."""

from __future__ import annotations

import json
import subprocess
import sys


class InventoryMCPClient:
    def __init__(self):
        self.proc: subprocess.Popen | None = None
        self.request_id = 0

    def __enter__(self):
        self.proc = subprocess.Popen(
            [sys.executable, "-m", "agent.mcp_servers.inventory_server"],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
        )
        self.call("initialize", {"protocolVersion": "2025-11-25", "capabilities": {}})
        return self

    def __exit__(self, exc_type, exc, tb):
        if self.proc:
            self.proc.terminate()

    def call(self, method: str, params: dict | None = None) -> dict:
        if not self.proc or not self.proc.stdin or not self.proc.stdout:
            raise RuntimeError("MCP client is not connected")

        self.request_id += 1
        request = {
            "jsonrpc": "2.0",
            "id": self.request_id,
            "method": method,
            "params": params or {},
        }

        self.proc.stdin.write(json.dumps(request) + "\n")
        self.proc.stdin.flush()

        response = json.loads(self.proc.stdout.readline())
        if "error" in response:
            raise RuntimeError(response["error"]["message"])

        return response["result"]

    def list_tools(self) -> list[dict]:
        return self.call("tools/list")["tools"]

    def call_tool(self, name: str, arguments: dict) -> dict:
        return self.call("tools/call", {"name": name, "arguments": arguments})
