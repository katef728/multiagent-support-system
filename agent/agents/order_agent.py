"""Order tracking specialist."""

from __future__ import annotations

from agent.agents.base import BaseSpecialist
from agent.models import AgentResult
from agent.security.policy_engine import verify_order_owner


class OrderAgent(BaseSpecialist):
    def handle(self, message: str, *, session_id: str, customer_id: str) -> AgentResult:
        _, citations = self.policy_context(message)
        order_id = self.extract_order_id(message)

        if order_id:
            self.memory.save_order_id(session_id, order_id)
        else:
            if not self.is_order_followup(message):
                return AgentResult(
                    answer=(
                        "I’m not sure what you need. I can help with order status, "
                        "refunds, returns, inventory, or escalation."
                    ),
                    citations=citations,
                    intent="general",
                )

            order_id = self.memory.get_order_id(session_id)

        if not order_id:
            return AgentResult(
                answer="Please provide your Walmart order ID so I can check this safely.",
                citations=citations,
                intent="order",
            )

        order, _ = self.execute_tool(
            "get_order",
            {"order_id": order_id},
            customer_id,
        )

        if not order.get("ok"):
            return AgentResult(
                answer=f"I couldn’t find order {order_id}. Please check the order ID and try again.",
                tool_calls=["get_order"],
                citations=citations,
                intent="order",
            )

        if not verify_order_owner(order, customer_id):
            return AgentResult(
                answer="I can’t show or modify that order because I can’t verify it belongs to you.",
                tool_calls=["get_order"],
                citations=citations + ["privacy-order-ownership"],
                blocked=True,
                intent="order",
            )

        if self.is_order_followup(message):
            answer = f"Order {order_id} for {order['item']} is currently {order['status']}."
        else:
            answer = f"I found order {order_id}: {order['item']} is {order['status']}."

        return AgentResult(
            answer=answer,
            tool_calls=["get_order"],
            citations=citations,
            intent="order",
        )

    @staticmethod
    def is_order_followup(message: str) -> bool:
        lowered = message.lower()

        return any(
            phrase in lowered
            for phrase in [
                "where",
                "order",
                "track",
                "status",
                "delivery",
                "shipping",
                "it",
            ]
        )
