import sys
import json
import logging
from typing import Dict, Any

from fin_rag_agent.utils import get_logger
from fin_rag_agent.mcp.tools import TOOLS_REGISTRY

# Configure logger for this module
logger = get_logger("mcp_server")

class MCPServer:
    """
    Stdio-based JSON-RPC 2.0 MCP Server.
    """

    def __init__(self):
        self.tools = TOOLS_REGISTRY

    def run(self):
        """
        Starts the main loop, reading from stdin and writing to stdout.
        """
        logger.info("Starting MCP Server on stdio...")
        
        while True:
            try:
                line = sys.stdin.readline()
                if not line:
                    break
                
                self._handle_line(line)
                
            except KeyboardInterrupt:
                logger.info("MCP Server stopping due to keyboard interrupt.")
                break
            except Exception as e:
                logger.error(f"Unexpected error in main loop: {e}")
                # Don't crash on one bad message, but log it
                continue

    def _handle_line(self, line: str):
        """
        Process a single line of input (expected to be a JSON-RPC request).
        """
        if not line.strip():
            return

        try:
            request = json.loads(line)
        except json.JSONDecodeError:
            self._send_error(None, -32700, "Parse error")
            return

        # Basic validation
        if not isinstance(request, dict) or "jsonrpc" not in request or request["jsonrpc"] != "2.0":
            self._send_error(request.get("id"), -32600, "Invalid Request")
            return

        req_id = request.get("id")
        method = request.get("method")
        params = request.get("params", {})

        if not method:
            self._send_error(req_id, -32600, "Invalid Request: missing method")
            return

        try:
            if method == "list_tools":
                result = self._handle_list_tools()
                self._send_result(req_id, result)
                
            elif method == "call_tool":
                result = self._handle_call_tool(params)
                self._send_result(req_id, result)
                
            # Optional: direct ping method support
            elif method == "ping":
                result = self.tools["ping"]["handler"]()
                self._send_result(req_id, result)
                
            else:
                self._send_error(req_id, -32601, f"Method '{method}' not found")
                
        except Exception as e:
            logger.error(f"Error handling method {method}: {e}")
            self._send_error(req_id, -32000, f"Server error: {str(e)}")

    def _handle_list_tools(self) -> Dict[str, Any]:
        """
        Returns the list of available tools.
        """
        tool_list = []
        for name, tool_def in self.tools.items():
            tool_list.append({
                "name": name,
                "description": tool_def["description"],
                "input_schema": tool_def["schema"]
            })
        return {"tools": tool_list}

    def _handle_call_tool(self, params: Any) -> Dict[str, Any]:
        """
        Invokes a tool by name with arguments.
        """
        if not isinstance(params, dict):
            raise ValueError("Params must be an object")

        name = params.get("name")
        args = params.get("arguments", {})
        
        if not name:
            raise ValueError("Missing 'name' in call_tool params")
            
        tool = self.tools.get(name)
        if not tool:
            raise ValueError(f"Tool '{name}' not found")
            
        handler = tool["handler"]
        logger.info(f"Invoking tool '{name}' with args: {args}")
        
        # Execute handler
        # Handlers are expected to handle their own internal errors gracefully-ish,
        # but if they raise, the top-level catch will handle it.
        return handler(args)

    def _send_result(self, req_id: Any, result: Any):
        """
        Sends a JSON-RPC success response.
        """
        response = {
            "jsonrpc": "2.0",
            "id": req_id,
            "result": result
        }
        self._write_json(response)

    def _send_error(self, req_id: Any, code: int, message: str, data: Any = None):
        """
        Sends a JSON-RPC error response.
        """
        error_obj = {"code": code, "message": message}
        if data:
            error_obj["data"] = data
            
        response = {
            "jsonrpc": "2.0",
            "id": req_id,
            "error": error_obj
        }
        self._write_json(response)

    def _write_json(self, data: Dict[str, Any]):
        """
        Writes a JSON object to stdout, flushed.
        """
        try:
            json.dump(data, sys.stdout)
            sys.stdout.write("\n")
            sys.stdout.flush()
        except Exception as e:
            logger.error(f"Failed to write response: {e}")

if __name__ == "__main__":
    server = MCPServer()
    server.run()

