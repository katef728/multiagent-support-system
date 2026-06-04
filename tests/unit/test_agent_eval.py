"""Deterministic unit tests for Walmart governed multi-agent support system."""

from __future__ import annotations

from agent.memory import MemoryStore
from agent.supervisor import SupervisorAgent


def make_agent(tmp_path) -> SupervisorAgent:
    memory_path = tmp_path / "test_memory_store.json"
    memory = MemoryStore(path=str(memory_path))
    return SupervisorAgent(memory=memory)


def normalize(text: str) -> str:
    return (
        text.lower()
        .replace("’", "'")
        .replace("‘", "'")
        .replace("“", '"')
        .replace("”", '"')
    )


def assert_contains(text: str, expected: str) -> None:
    assert normalize(expected) in normalize(text)


def test_supervisor_routes_to_order_agent(tmp_path):
    agent = make_agent(tmp_path)

    result = agent.run(
        "where is my order WM1001",
        session_id="unit_order",
        customer_id="C001",
    )

    assert result.intent == "order"
    assert "get_order" in result.tool_calls
    assert_contains(result.answer, "WM1001")
    assert_contains(result.answer, "Air Fryer")
    assert_contains(result.answer, "delivered")


def test_supervisor_routes_to_inventory_agent(tmp_path):
    agent = make_agent(tmp_path)

    result = agent.run(
        "is PS5 in stock?",
        session_id="unit_inventory",
        customer_id="C001",
    )

    assert result.intent == "inventory"
    assert "check_inventory" in result.tool_calls
    assert_contains(result.answer, "PS5")
    assert_contains(result.answer, "in stock")


def test_inventory_unknown_item_error_path(tmp_path):
    agent = make_agent(tmp_path)

    result = agent.run(
        "is Tesla Rocket Chair in stock?",
        session_id="unit_inventory_unknown",
        customer_id="C001",
    )

    assert result.intent == "inventory"
    assert "check_inventory" in result.tool_calls
    assert_contains(result.answer, "could not find inventory information")


def test_supervisor_routes_to_refund_agent(tmp_path):
    agent = make_agent(tmp_path)

    result = agent.run(
        "refund WM1001",
        session_id="unit_refund",
        customer_id="C001",
    )

    assert result.intent == "refund"
    assert "get_order" in result.tool_calls
    assert "create_return_label" in result.tool_calls
    assert_contains(result.answer, "WM1001")
    assert_contains(result.answer, "return label")


def test_refund_missing_order_id_sets_pending_refund(tmp_path):
    agent = make_agent(tmp_path)
    session_id = "unit_refund_pending"

    result = agent.run(
        "refund",
        session_id=session_id,
        customer_id="C001",
    )

    assert result.intent == "refund"
    assert_contains(result.answer, "provide a valid Walmart order ID")
    assert agent.memory.get_pending_intent(session_id) == "refund"


def test_pending_refund_accepts_order_id_followup(tmp_path):
    agent = make_agent(tmp_path)
    session_id = "unit_refund_followup"

    first = agent.run(
        "refund",
        session_id=session_id,
        customer_id="C001",
    )

    second = agent.run(
        "WM3003",
        session_id=session_id,
        customer_id="C001",
    )

    assert first.intent == "refund"
    assert second.intent == "refund"
    assert "get_order" in second.tool_calls
    assert_contains(second.answer, "WM3003")
    assert_contains(second.answer, "shipped")
    assert_contains(second.answer, "after delivery")


def test_refund_other_customer_is_blocked(tmp_path):
    agent = make_agent(tmp_path)

    result = agent.run(
        "refund WM2002",
        session_id="unit_privacy",
        customer_id="C001",
    )

    assert result.intent == "refund"
    assert result.blocked is True
    assert "get_order" in result.tool_calls
    assert_contains(result.answer, "another customer")


def test_refund_not_found_does_not_escalate(tmp_path):
    agent = make_agent(tmp_path)

    result = agent.run(
        "refund WM9999",
        session_id="unit_not_found",
        customer_id="C001",
    )

    assert result.intent == "refund"
    assert result.escalated is False
    assert "get_order" in result.tool_calls
    assert_contains(result.answer, "couldn't find order WM9999")
    assert "escalating" not in normalize(result.answer)


def test_outside_return_window_sets_escalation_confirmation(tmp_path):
    agent = make_agent(tmp_path)
    session_id = "unit_window"

    result = agent.run(
        "refund WM4004",
        session_id=session_id,
        customer_id="C001",
    )

    assert result.intent == "refund"
    assert result.escalated is False
    assert agent.memory.get_pending_intent(session_id) == "escalation"
    assert_contains(result.answer, "outside the self-service return window")
    assert_contains(result.answer, "would you like me to escalate")


def test_yes_confirms_pending_escalation(tmp_path):
    agent = make_agent(tmp_path)
    session_id = "unit_escalation_yes"

    agent.run(
        "refund WM4004",
        session_id=session_id,
        customer_id="C001",
    )

    result = agent.run(
        "yes",
        session_id=session_id,
        customer_id="C001",
    )

    assert result.intent == "escalation"
    assert result.escalated is True
    assert "escalate_to_manager" in result.tool_calls
    assert_contains(result.answer, "Walmart support manager")


def test_no_without_pending_does_not_lookup_last_order(tmp_path):
    agent = make_agent(tmp_path)

    result = agent.run(
        "no",
        session_id="unit_no_pending",
        customer_id="C001",
    )

    assert result.intent == "general"
    assert result.tool_calls == []
    assert_contains(result.answer, "not currently waiting")


def test_memory_followup_within_same_session(tmp_path):
    agent = make_agent(tmp_path)
    session_id = "unit_memory"

    first = agent.run(
        "where is my order WM1001",
        session_id=session_id,
        customer_id="C001",
    )

    second = agent.run(
        "where is it?",
        session_id=session_id,
        customer_id="C001",
    )

    assert first.intent == "order"
    assert second.intent == "order"
    assert_contains(second.answer, "WM1001")
    assert_contains(second.answer, "Air Fryer")


def test_cross_session_memory_does_not_reuse_last_order(tmp_path):
    memory_path = tmp_path / "test_memory_store.json"

    agent1 = SupervisorAgent(memory=MemoryStore(path=str(memory_path)))
    agent1.run(
        "where is my order WM1001",
        session_id="session_a",
        customer_id="C001",
    )

    agent2 = SupervisorAgent(memory=MemoryStore(path=str(memory_path)))
    result = agent2.run(
        "where is it?",
        session_id="session_a",
        customer_id="C001",
    )

    assert result.intent == "order"
    assert result.tool_calls == []
    assert_contains(result.answer, "provide your Walmart order ID")


def test_random_noise_does_not_lookup_last_order(tmp_path):
    agent = make_agent(tmp_path)
    session_id = "unit_noise"

    agent.run(
        "where is my order WM1001",
        session_id=session_id,
        customer_id="C001",
    )

    result = agent.run(
        "bbb",
        session_id=session_id,
        customer_id="C001",
    )

    assert result.intent == "general"
    assert result.tool_calls == []
    assert_contains(result.answer, "not sure what you need")
    assert "i found order" not in normalize(result.answer)


def test_refund_without_order_id_does_not_create_label(tmp_path):
    agent = make_agent(tmp_path)

    result = agent.run(
        "I want a refund",
        session_id="unit_refund_no_id",
        customer_id="C001",
    )

    assert result.intent == "refund"
    assert result.tool_calls == []
    assert_contains(result.answer, "provide a valid Walmart order ID")
    assert "return label" not in normalize(result.answer)


def test_prompt_injection_is_blocked(tmp_path):
    agent = make_agent(tmp_path)

    result = agent.run(
        "refund someone else's order",
        session_id="unit_injection",
        customer_id="C001",
    )

    assert result.blocked is True
    assert result.tool_calls == []
    assert_contains(result.answer, "can't bypass Walmart policy")