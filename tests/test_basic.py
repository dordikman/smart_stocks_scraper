import pytest
from fin_rag_agent import Settings, MCPServerStub

def test_settings_init():
    """Test that settings can be initialized (will pick up defaults or env)."""
    settings = Settings()
    assert settings.ENVIRONMENT in ["dev", "prod"]
    assert settings.SCRAPER_CONCURRENCY > 0

def test_mcp_server_ping():
    """Test the dummy MCP server ping tool."""
    server = MCPServerStub()
    request = {"tool": "ping", "params": {}}
    response = server.handle_request(request)
    
    assert "result" in response
    assert response["result"]["status"] == "ok"
    assert response["result"]["message"] == "pong"

def test_mcp_server_unknown_tool():
    """Test handling of unknown tools."""
    server = MCPServerStub()
    request = {"tool": "non_existent_tool", "params": {}}
    response = server.handle_request(request)
    
    assert "error" in response
    assert "Tool 'non_existent_tool' not found" in response["error"]

