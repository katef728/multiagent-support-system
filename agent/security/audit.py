"""Append-only audit logging for governance."""

from __future__ import annotations

import hashlib
import json
import os
from datetime import datetime
from typing import Any
from uuid import uuid4


AUDIT_PATH = "results/audit_log.jsonl"


def _hash(value: Any) -> str:
    raw = json.dumps(value, sort_keys=True, default=str)
    return hashlib.sha256(raw.encode()).hexdigest()[:16]


def audit_event(event: dict[str, Any]) -> None:
    os.makedirs("results", exist_ok=True)
    record = {
        "run_id": event.get("run_id", str(uuid4())),
        "timestamp": datetime.now().isoformat(),
        **event,
    }
    with open(AUDIT_PATH, "a") as f:
        f.write(json.dumps(record, default=str) + "\n")


def audit_tool_decision(
    *,
    user_id: str,
    tool: str,
    args: dict[str, Any],
    decision: str,
    reason: str,
) -> None:
    audit_event(
        {
            "event": "permission_decision",
            "user_id": user_id,
            "tool": tool,
            "args_hash": _hash(args),
            "decision": decision,
            "reason": reason,
        }
    )
