"""Tool registry for function calling."""

from __future__ import annotations

from agent.tools.inventory_mcp_client import InventoryMCPClient
from agent.tools.order_tools import get_order
from agent.tools.refund_tools import create_return_label


def check_inventory(item: str) -> dict:
    with InventoryMCPClient() as client:
        return client.call_tool("inventory__check_inventory", {"item": item})


def escalate_to_manager(reason: str) -> dict:
    return {"ok": True, "ticket_id": "HITL-1001", "reason": reason}


class ToolRegistry:
    def __init__(self):
        self.tools = {
            "get_order": get_order,
            "create_return_label": create_return_label,
            "check_inventory": check_inventory,
            "escalate_to_manager": escalate_to_manager,
        }

    def execute(self, name: str, args: dict) -> dict:
        if name not in self.tools:
            return {"ok": False, "error": f"unknown tool {name}"}

        try:
            return self.tools[name](**args)
        except TypeError as exc:
            return {"ok": False, "error": f"bad tool args: {exc}"}
