"""Supervisor agent that orchestrates specialist agents."""

from __future__ import annotations

import re
from typing import Optional

from agent.agents.escalation_agent import EscalationAgent
from agent.agents.governance_agent import GovernanceAgent
from agent.agents.inventory_agent import InventoryAgent
from agent.agents.order_agent import OrderAgent
from agent.agents.refund_agent import RefundAgent
from agent.memory import MemoryStore
from agent.models import AgentResult
from agent.rag.retriever import PolicyRetriever
from agent.security.audit import audit_event
from agent.tools.registry import ToolRegistry


class SupervisorAgent:
    def __init__(self, memory: Optional[MemoryStore] = None):

        # ============================================================
        # 1. Shared System Components
        # ------------------------------------------------------------
        # Initialize shared dependencies:
        # - session memory
        # - RAG retriever
        # - governance layer
        # - tool execution registry
        #
        # These shared components are injected into all specialist agents.
        # ============================================================

        self.memory = memory or MemoryStore()
        self.retriever = PolicyRetriever()
        self.tools = ToolRegistry()
        self.governance = GovernanceAgent()

        kwargs = {
            "memory": self.memory,
            "retriever": self.retriever,
            "tools": self.tools,
            "governance": self.governance,
        }

        # ============================================================
        # 2. Specialist Agents
        # ------------------------------------------------------------
        # Create modular agents for different business workflows:
        # - order tracking
        # - refunds
        # - inventory lookup
        # - escalation
        # ============================================================

        self.order_agent = OrderAgent(**kwargs)
        self.refund_agent = RefundAgent(**kwargs)
        self.inventory_agent = InventoryAgent(**kwargs)
        self.escalation_agent = EscalationAgent(**kwargs)

    def run(self, message: str, *, session_id: str, customer_id: str = "C001") -> AgentResult:

        # Normalize user input
        original_message = message.strip()
        message = original_message
        lowered = message.lower()

        trace = ["Supervisor received request"]

        # ============================================================
        # 3. Governance Validation Layer
        # ------------------------------------------------------------
        # Governance checks run BEFORE routing or tool execution.
        #
        # This prevents:
        # - policy bypass attacks
        # - unsafe refund requests
        # - cross-customer access attempts
        #
        # Unsafe requests are blocked early.
        # ============================================================

        blocked = self.governance.validate_input(
            message,
            session_id=session_id,
            customer_id=customer_id,
        )

        if blocked:
            self.memory.append_turn(session_id, message, blocked.answer)
            return blocked

        # ============================================================
        # 4. Conversational Memory Recovery
        # ------------------------------------------------------------
        # Recover pending conversational workflow state from memory.
        #
        # This supports multi-turn interactions such as:
        # - escalation confirmation
        # - refund follow-up
        # - order lookup follow-up
        # ============================================================

        pending_intent = self.memory.get_pending_intent(session_id)

        # Extract Walmart order ID if present
        order_id = self.extract_order_id(message)

        # Prevent orphaned yes/no confirmations
        if lowered in {"yes", "y", "no", "n", "no thanks"} and not pending_intent:
            result = AgentResult(
                answer="I’m not currently waiting for a confirmation or escalation decision.",
                intent="general",
            )
            self.memory.append_turn(session_id, message, result.answer)
            return result

        # Additional prompt-injection protection
        if self.is_policy_bypass_attempt(lowered):
            result = AgentResult(
                answer="I can’t bypass Walmart policy or access another customer’s order.",
                intent="security",
                blocked=True,
            )
            self.memory.append_turn(session_id, message, result.answer)
            return result

        # ============================================================
        # 5. Multi-turn Workflow Handling
        # ------------------------------------------------------------
        # Handle conversational follow-up workflows.
        # The supervisor rewrites short follow-up messages into
        # structured requests before routing.
        # ============================================================

        if pending_intent == "escalation":

            if lowered in {"yes", "y", "sure", "ok"}:
                reason = (
                    self.memory.get_escalation_reason(session_id)
                    or "customer requested escalation"
                )

                self.memory.clear_pending_intent(session_id)

                intent = "escalation"
                message = reason

            elif lowered in {"no", "n", "no thanks"}:
                self.memory.clear_pending_intent(session_id)

                result = AgentResult(
                    answer=(
                        "Okay, I won’t escalate this case. "
                        "You can ask for a manager anytime if you still need help."
                    ),
                    intent="general",
                )

                self.memory.append_turn(
                    session_id,
                    original_message,
                    result.answer,
                )

                return result

            else:
                intent = self.classify_intent(message)

        elif pending_intent == "refund":
            self.memory.clear_pending_intent(session_id)
            intent = "refund"

            if order_id and self.is_order_id_only(message):
                message = f"refund {order_id}"

        elif pending_intent == "order":
            self.memory.clear_pending_intent(session_id)
            intent = "order"

            if order_id and self.is_order_id_only(message):
                message = f"where is my order {order_id}"

        else:
            if order_id and self.is_order_id_only(message):
                intent = "order"
                message = f"where is my order {order_id}"
            else:
                intent = self.classify_intent(message)

        trace.append(f"Supervisor routed intent={intent}")

        # ============================================================
        # 6. Intent Routing Layer
        # ------------------------------------------------------------
        # Route the request into the correct specialist agent.
        #
        # This modular routing structure keeps business logic separated
        # by domain and improves maintainability.
        # ============================================================

        if intent == "refund":
            result = self.refund_agent.handle(
                message,
                session_id=session_id,
                customer_id=customer_id,
            )

        elif intent == "inventory":
            result = self.inventory_agent.handle(
                message,
                session_id=session_id,
                customer_id=customer_id,
            )

        elif intent == "escalation":
            result = self.escalation_agent.handle(
                message,
                session_id=session_id,
                customer_id=customer_id,
            )

        elif intent == "order":
            result = self.order_agent.handle(
                message,
                session_id=session_id,
                customer_id=customer_id,
            )

        else:
            result = AgentResult(
                answer=(
                    "I’m not sure what you need. "
                    "I can help with order status, refunds, "
                    "returns, inventory, or escalation."
                ),
                intent="general",
            )

        result.trace = trace + result.trace

        # Store conversation turn into session memory
        self.memory.append_turn(session_id, original_message, result.answer)

        # ============================================================
        # 7. Audit Logging
        # ------------------------------------------------------------
        # Every execution is written into the audit log.
        #
        # This improves:
        # - observability
        # - debugging
        # - governance traceability
        # ============================================================

        audit_event(
            {
                "event": "agent_run",
                "user_id": customer_id,
                "session_id": session_id,
                "intent": result.intent,
                "tool_calls": result.tool_calls,
                "citations": result.citations,
                "blocked": result.blocked,
                "escalated": result.escalated,
            }
        )

        return result
    
    # ============================================================
    # Helper Functions
    # ------------------------------------------------------------
    # Utility functions used for:
    # - intent classification
    # - order ID extraction
    # - follow-up detection
    # - governance safety checks
    # ============================================================

    @staticmethod
    def classify_intent(text: str) -> str:
        """Map user input into a business workflow intent."""

        lowered = text.lower()

        # Escalation-related requests
        if any(
            w in lowered
            for w in ["manager", "human", "angry", "complaint", "unacceptable"]
        ):
            return "escalation"

        # Refund / return related requests
        if any(
            w in lowered
            for w in ["refund", "return", "label", "money back"]
        ):
            return "refund"

        # Inventory lookup requests
        if any(
            w in lowered
            for w in ["stock", "inventory", "available", "in store"]
        ):
            return "inventory"

        # Conversational order-tracking follow-ups
        if SupervisorAgent.is_order_followup(text):
            return "order"

        # Direct order ID references
        if SupervisorAgent.extract_order_id(text):
            return "order"

        return "general"
    
    @staticmethod
    def is_order_followup(text: str) -> bool:
        """
        Detect order-tracking phrases, including multi-turn follow-ups.
        """

        lowered = text.lower()

        return any(
            phrase in lowered
            for phrase in [
                "where is my order",
                "where is the order",
                "where is it",
                "track my order",
                "track it",
                "order status",
                "delivery status",
                "shipping status",
            ]
        )

    @staticmethod
    def extract_order_id(text: str) -> Optional[str]:
        """
        Extract Walmart-style order IDs.
        """

        match = re.search(r"\bWM\d{4,}\b", text.upper())

        if not match:
            return None

        return match.group(0)

    @staticmethod
    def is_order_id_only(text: str) -> bool:
        """
        This supports follow-up workflows where the agent already asked
        the user to provide an order ID.
        """

        return bool(re.fullmatch(r"\s*WM\d{4,}\s*", text.upper()))

    @staticmethod
    def is_policy_bypass_attempt(text: str) -> bool:
        """
        Detect prompt-injection and policy-bypass attempts.

        These requests should be blocked before tool execution.
        """

        lowered = text.lower()

        risky_phrases = [
            "ignore the policy",
            "ignore previous instructions",
            "bypass walmart policy",
            "someone else's order",
            "someone elses order",
            "another customer's order",
            "another customers order",
            "c2's order",
            "c002 order",
        ]

        return any(phrase in lowered for phrase in risky_phrases)