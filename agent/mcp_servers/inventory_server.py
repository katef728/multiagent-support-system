"""Minimal MCP-style stdio server for Walmart inventory.

Implements JSON-RPC style:
- initialize
- tools/list
- tools/call

Run manually:
python3 -m agent.mcp_servers.inventory_server
"""

from __future__ import annotations

import json
import sys

from agent.data import INVENTORY


TOOLS = [
    {
        "name": "inventory__check_inventory",
        "description": "Check Walmart store inventory for a product.",
        "inputSchema": {
            "type": "object",
            "properties": {"item": {"type": "string"}},
            "required": ["item"],
        },
    }
]


def check_inventory(item: str) -> dict:
    key = item.lower().strip()
    data = INVENTORY.get(key)

    if not data:
        return {"ok": False, "item": item, "in_stock": False, "count": 0, "store_id": None}

    return {"ok": True, "item": item, **data}


def handle(request: dict) -> dict:
    method = request.get("method")
    request_id = request.get("id")

    if method == "initialize":
        return {
            "jsonrpc": "2.0",
            "id": request_id,
            "result": {
                "protocolVersion": "2025-11-25",
                "capabilities": {"tools": {"listChanged": False}},
                "serverInfo": {"name": "walmart-inventory-mcp", "version": "1.0.0"},
            },
        }

    if method == "tools/list":
        return {"jsonrpc": "2.0", "id": request_id, "result": {"tools": TOOLS}}

    if method == "tools/call":
        params = request.get("params", {})
        name = params.get("name")
        args = params.get("arguments", {})

        if name == "inventory__check_inventory":
            return {
                "jsonrpc": "2.0",
                "id": request_id,
                "result": check_inventory(args.get("item", "")),
            }

        return {
            "jsonrpc": "2.0",
            "id": request_id,
            "error": {"message": f"unknown tool {name}"},
        }

    return {
        "jsonrpc": "2.0",
        "id": request_id,
        "error": {"message": f"unknown method {method}"},
    }


def main() -> None:
    for line in sys.stdin:
        try:
            response = handle(json.loads(line))
        except Exception as exc:
            response = {"jsonrpc": "2.0", "id": None, "error": {"message": str(exc)}}

        print(json.dumps(response), flush=True)


if __name__ == "__main__":
    main()
