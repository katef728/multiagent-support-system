"""Tool permission engine.

The agent proposes tool calls.
The policy engine decides allow / ask / deny outside the specialist agent logic.
"""


def authorize_tool(tool_name: str, tool_args: dict, customer_id: str) -> dict:
    if tool_name in {"get_order", "check_inventory"}:
        return {"decision": "allow", "reason": "read-only tool allowed"}
    
    if tool_name == "create_return_label":
        if tool_args.get("customer_id") and tool_args.get("customer_id") != customer_id:
            return {"decision": "deny", "reason": "cross-customer return blocked"}
        return {"decision": "allow", "reason": "verified customer return"}

    if tool_name == "escalate_to_manager":
        return {"decision": "ask", "reason": "human-in-the-loop escalation"}

    return {"decision": "deny", "reason": "unknown tool denied by default"}


def verify_order_owner(order: dict, customer_id: str) -> bool:
    return order.get("customer_id") == customer_id


def requires_human_approval(action: str, order: dict) -> bool:
    return action == "refund" and float(order.get("value", 0)) >= 500
