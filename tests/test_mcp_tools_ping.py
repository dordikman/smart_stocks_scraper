import pytest
from fin_rag_agent.mcp.tools import ping

def test_mcp_tools_ping():
    """Test the ping tool handler directly."""
    result = ping()
    assert result["status"] == "ok"
    assert "message" in result
    assert "timestamp" in result

