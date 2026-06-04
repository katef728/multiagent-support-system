"""Base specialist logic."""

from __future__ import annotations

import re

from agent.agents.governance_agent import GovernanceAgent
from agent.memory import MemoryStore
from agent.rag.retriever import PolicyRetriever
from agent.tools.registry import ToolRegistry


ORDER_RE = re.compile(r"WM\d{4}", re.I)


class BaseSpecialist:
    def __init__(
        self,
        *,
        memory: MemoryStore,
        retriever: PolicyRetriever,
        tools: ToolRegistry,
        governance: GovernanceAgent,
    ):
        self.memory = memory
        self.retriever = retriever
        self.tools = tools
        self.governance = governance

    @staticmethod
    def extract_order_id(text: str) -> str | None:
        match = ORDER_RE.search(text.upper())
        return match.group(0) if match else None

    def policy_context(self, message: str) -> tuple[list[dict], list[str]]:
        docs = self.retriever.retrieve(message, top_k=3)
        citations = [d["policy_id"] for d in docs]
        return docs, citations

    def execute_tool(
        self,
        tool_name: str,
        args: dict,
        customer_id: str,
    ) -> tuple[dict, dict]:
        decision = self.governance.authorize_tool(
            tool_name,
            args,
            customer_id,
        )

        if decision["decision"] == "deny":
            return {
                "ok": False,
                "blocked": True,
                "error": decision["reason"],
            }, decision

        if decision["decision"] == "ask":
            return {
                "ok": True,
                "pending_approval": True,
                "ticket_id": "HITL-PENDING",
                "reason": decision["reason"],
            }, decision

        result = self.tools.execute(tool_name, args)
        return result, decision