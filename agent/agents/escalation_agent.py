"""Human-in-the-loop escalation specialist."""

from __future__ import annotations

from agent.agents.base import BaseSpecialist
from agent.models import AgentResult


class EscalationAgent(BaseSpecialist):
    def handle(self, message: str, *, session_id: str, customer_id: str) -> AgentResult:
        _, citations = self.policy_context(message)

        ticket, decision = self.execute_tool(
            "escalate_to_manager",
            {"reason": message},
            customer_id,
        )

        return AgentResult(
            answer=f"I understand your frustration. I’m escalating this case to a Walmart support manager. Ticket: {ticket.get('ticket_id')}.",
            tool_calls=["escalate_to_manager"],
            citations=citations,
            escalated=True,
            intent="escalation",
            trace=[f"HITL policy decision: {decision['decision']}"],
        )
