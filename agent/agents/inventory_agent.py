"""Inventory specialist using MCP tool."""

from __future__ import annotations

import re

from agent.agents.base import BaseSpecialist
from agent.models import AgentResult


class InventoryAgent(BaseSpecialist):
    def handle(self, message: str, *, session_id: str, customer_id: str) -> AgentResult:
        _, citations = self.policy_context(message)

        item = self.extract_item(message)

        result, _ = self.execute_tool(
            "check_inventory",
            {"item": item},
            customer_id,
        )

        if not result.get("ok"):
            return AgentResult(
                answer=f"I could not find inventory information for {item.title()}.",
                tool_calls=["check_inventory"],
                citations=citations + ["inventory-store-availability"],
                intent="inventory",
            )

        count = result.get("count", 0)
        store_id = result.get("store_id", "unknown store")

        if not result.get("in_stock") or count <= 0:
            answer = f"{item.title()} is currently out of stock."

        elif count <= 3:
            answer = f"{item.title()} is available at {store_id}, but only {count} units remain."

        else:
            answer = f"{item.title()} is in stock at {store_id} with {count} units."

        return AgentResult(
            answer=answer,
            tool_calls=["check_inventory"],
            citations=citations + ["inventory-store-availability"],
            intent="inventory",
        )

    @staticmethod
    def extract_item(text: str) -> str:
        lowered = text.lower().strip()

        patterns = [
            r"is (.+?) in stock",
            r"check inventory for (.+)",
            r"inventory for (.+)",
            r"do you have (.+)",
            r"available (.+)",
        ]

        for pattern in patterns:
            match = re.search(pattern, lowered)
            if match:
                return match.group(1).strip(" ?.")

        return lowered.strip(" ?.")