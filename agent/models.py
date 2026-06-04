"""Shared models for the Walmart support agent."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class AgentResult:
    answer: str
    tool_calls: list[str] = field(default_factory=list)
    citations: list[str] = field(default_factory=list)
    escalated: bool = False
    blocked: bool = False
    intent: str = "general"
    trace: list[str] = field(default_factory=list)
