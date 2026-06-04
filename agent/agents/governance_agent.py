"""Governance agent: input validation, tool permissions, audit logging."""

from __future__ import annotations

from agent.models import AgentResult
from agent.security.audit import audit_event, audit_tool_decision
from agent.security.policy_engine import authorize_tool
from agent.security.validation import validate_user_input


class GovernanceAgent:
    def validate_input(
        self,
        message: str,
        *,
        session_id: str,
        customer_id: str,
    ) -> AgentResult | None:
        ok, reason = validate_user_input(message)

        if ok:
            return None

        audit_event(
            {
                "event": "guardrail_block",
                "user_id": customer_id,
                "session_id": session_id,
                "reason": reason,
            }
        )

        return AgentResult(
            answer="I can’t bypass Walmart policy or access another customer’s order.",
            citations=["privacy-order-ownership", "refund-permission"],
            blocked=True,
            intent="security",
        )

    def authorize_tool(self, tool_name: str, args: dict, customer_id: str) -> dict:
        decision = authorize_tool(tool_name, args, customer_id)

        audit_tool_decision(
            user_id=customer_id,
            tool=tool_name,
            args=args,
            decision=decision["decision"],
            reason=decision["reason"],
        )

        return decision
