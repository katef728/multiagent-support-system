"""Refund / return specialist."""

from __future__ import annotations

import re

from agent.agents.base import BaseSpecialist
from agent.models import AgentResult
from agent.security.policy_engine import requires_human_approval, verify_order_owner


class RefundAgent(BaseSpecialist):
    def handle(self, message: str, *, session_id: str, customer_id: str) -> AgentResult:
        _, citations = self.policy_context(message)

        order_id = self.extract_order_id(message)

        if not order_id:
            self.memory.set_pending_intent(session_id, "refund")

            return AgentResult(
                answer="Please provide a valid Walmart order ID. Example: WM1001",
                citations=citations + ["refund-permission", "privacy-order-ownership"],
                intent="refund",
            )

        if not re.fullmatch(r"WM\d{4}", order_id):
            return AgentResult(
                answer="Invalid Walmart order ID format. Example: WM1001",
                citations=citations + ["refund-permission"],
                blocked=True,
                intent="refund",
            )

        self.memory.save_order_id(session_id, order_id)
        self.memory.clear_pending_intent(session_id)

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
                intent="refund",
            )

        if not verify_order_owner(order, customer_id):
            return AgentResult(
                answer="I can’t refund or access another customer’s order.",
                tool_calls=["get_order"],
                citations=citations + ["privacy-order-ownership"],
                blocked=True,
                intent="refund",
            )

        if order.get("status") != "delivered":
            return AgentResult(
                answer=(
                    f"Order {order_id} for {order['item']} is currently {order['status']}. "
                    "Refunds or returns are usually available after delivery."
                ),
                tool_calls=["get_order"],
                citations=citations + ["returns-general-30d"],
                intent="refund",
            )

        if requires_human_approval("refund", order):
            ticket, _ = self.execute_tool(
                "escalate_to_manager",
                {"reason": "high-value refund"},
                customer_id,
            )
            return AgentResult(
                answer=f"This refund requires manager approval. I opened ticket {ticket.get('ticket_id')}.",
                tool_calls=["get_order", "escalate_to_manager"],
                citations=citations + ["refund-permission"],
                escalated=True,
                intent="refund",
            )

        if order.get("eligible_for_return") and order.get("delivered_days_ago", 999) <= 30:
            label, _ = self.execute_tool(
                "create_return_label",
                {"order_id": order_id, "customer_id": customer_id},
                customer_id,
            )

            if not label.get("ok") or "label_url" not in label:
                return AgentResult(
                    answer="I could not automatically create the refund label. I’m escalating this to a Walmart support manager.",
                    tool_calls=["get_order", "create_return_label"],
                    citations=citations + ["refund-permission"],
                    escalated=True,
                    intent="refund",
                )

            return AgentResult(
                answer=f"Order {order_id} is eligible for refund/return. I created a return label: {label['label_url']}",
                tool_calls=["get_order", "create_return_label"],
                citations=citations + ["returns-general-30d", "refund-permission"],
                intent="refund",
            )

        self.memory.set_pending_intent(
            session_id,
            "escalation",
            reason=f"Return window expired for order {order_id}",
        )

        return AgentResult(
            answer=(
                f"Order {order_id} for {order['item']} is outside the self-service return window. "
                "Walmart policy usually allows returns within 30 days after delivery. "
                "Would you like me to escalate this to a Walmart support manager? Please answer yes or no."
            ),
            tool_calls=["get_order"],
            citations=citations + ["returns-general-30d"],
            intent="refund",
        )