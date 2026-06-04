from agent.tools.registry import ToolRegistry, check_inventory


def test_inventory_mcp_tool():
    result = check_inventory("air fryer")
    assert result["ok"] is True
    assert result["count"] == 6


def test_tool_registry_unknown_tool():
    registry = ToolRegistry()
    result = registry.execute("unknown_tool", {})
    assert result["ok"] is False
