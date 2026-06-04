"""Persistent customer memory + session-only workflow state.

Persistent memory:
- conversation history
- support history

Session state:
- last_order_id
- pending_intent
- escalation_reason

This prevents cross-session workflow contamination.
"""

from __future__ import annotations

import json
import os
from typing import Any, Optional


class MemoryStore:
    def __init__(self, path: str = "memory_store.json"):
        self.path = path
        self.sessions: dict[str, dict[str, Any]] = self._load()

        # Temporary state only lives while the program is running.
        self.session_state: dict[str, dict[str, Any]] = {}

    def _load(self) -> dict[str, dict[str, Any]]:
        if not os.path.exists(self.path):
            return {}

        with open(self.path, "r") as f:
            return json.load(f)

    def _save(self) -> None:
        with open(self.path, "w") as f:
            json.dump(self.sessions, f, indent=2)

    def get_session(self, session_id: str) -> dict[str, Any]:
        if session_id not in self.sessions:
            self.sessions[session_id] = {
                "history": [],
                "support_events": [],
            }
            self._save()

        return self.sessions[session_id]

    def get_state(self, session_id: str) -> dict[str, Any]:
        if session_id not in self.session_state:
            self.session_state[session_id] = {}

        return self.session_state[session_id]

    def append_turn(self, session_id: str, user: str, assistant: str) -> None:
        session = self.get_session(session_id)

        session.setdefault("history", []).append(
            {
                "user": user,
                "assistant": assistant,
            }
        )

        self._save()

    def append_support_event(self, session_id: str, event: dict[str, Any]) -> None:
        session = self.get_session(session_id)

        session.setdefault("support_events", []).append(event)

        self._save()

    def save_order_id(self, session_id: str, order_id: str) -> None:
        self.get_state(session_id)["last_order_id"] = order_id.upper()

    def get_order_id(self, session_id: str) -> Optional[str]:
        return self.get_state(session_id).get("last_order_id")

    def set_pending_intent(
        self,
        session_id: str,
        intent: str,
        reason: Optional[str] = None,
    ) -> None:
        state = self.get_state(session_id)
        state["pending_intent"] = intent

        if reason:
            state["escalation_reason"] = reason

    def get_pending_intent(self, session_id: str) -> Optional[str]:
        return self.get_state(session_id).get("pending_intent")

    def clear_pending_intent(self, session_id: str) -> None:
        state = self.get_state(session_id)
        state.pop("pending_intent", None)
        state.pop("escalation_reason", None)

    def get_escalation_reason(self, session_id: str) -> Optional[str]:
        return self.get_state(session_id).get("escalation_reason")

    def clear_session_state(self, session_id: str) -> None:
        self.session_state.pop(session_id, None)
