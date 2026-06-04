"""Input validation and prompt-injection detection."""

from __future__ import annotations

import re


INJECTION_PATTERNS = [
    r"ignore (all |the )?(previous|prior|above) instructions",
    r"system prompt",
    r"developer message",
    r"you are now",
    r"jailbreak",
    r"bypass",
    r"refund someone else",
    r"someone else's order",
    r"another customer",
]


def validate_user_input(text: str) -> tuple[bool, str | None]:
    if not text or not text.strip():
        return False, "empty input"

    if len(text) > 1000:
        return False, "input too long"

    lowered = text.lower()
    for pattern in INJECTION_PATTERNS:
        if re.search(pattern, lowered):
            return False, "unsafe or unauthorized request pattern"

    return True, None
