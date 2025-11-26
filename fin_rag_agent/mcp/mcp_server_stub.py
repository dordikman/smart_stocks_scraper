from typing import Dict, Any, Callable
from fin_rag_agent.utils import get_logger

logger = get_logger("mcp_server")

class MCPServerStub:
    """
    A stub for the Model Context Protocol (MCP) Server.
    Later, this will implement the full JSON-RPC over stdio protocol.
    It will expose tools like 'get_strong_stocks', 'get_investment_insights' to an LLM agent.
    """

    def __init__(self):
        self.tools: Dict[str, Callable] = {}
        # Register default tools
        self.register_tool("ping", self._ping)

    def register_tool(self, name: str, handler: Callable[..., Dict[str, Any]]):
        """
        Registers a tool with the server.
        """
        self.tools[name] = handler
        logger.info(f"Registered tool: {name}")

    def _ping(self, *args, **kwargs) -> Dict[str, Any]:
        """
        A simple ping tool to verify connectivity.
        """
        return {"status": "ok", "message": "pong"}

    def handle_request(self, request: Dict[str, Any]) -> Dict[str, Any]:
        """
        Simulates handling a request.
        In a real MCP server, this would parse JSON-RPC messages.
        For now, we expect a dict with 'tool' and 'params'.
        """
        tool_name = request.get("tool")
        params = request.get("params", {})

        if not tool_name:
            return {"error": "No tool specified"}

        handler = self.tools.get(tool_name)
        if not handler:
            return {"error": f"Tool '{tool_name}' not found"}

        try:
            logger.info(f"Executing tool: {tool_name}")
            result = handler(**params)
            return {"result": result}
        except Exception as e:
            logger.error(f"Error executing tool {tool_name}: {e}")
            return {"error": str(e)}

