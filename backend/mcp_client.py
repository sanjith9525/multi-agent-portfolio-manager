import os
import asyncio
from typing import List, Optional, Any, Dict
from contextlib import AsyncExitStack

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from langchain_core.tools import StructuredTool
from langchain_core.pydantic_v1 import BaseModel, create_model, Field

def _json_schema_to_pydantic(name: str, schema: Dict[str, Any]) -> Any:
    """
    Convert a JSON Schema to a Pydantic model dynamically.
    """
    fields = {}
    if "properties" in schema:
        for prop_name, prop_def in schema["properties"].items():
            prop_type = Any
            if prop_def.get("type") == "string":
                prop_type = str
            elif prop_def.get("type") == "integer":
                prop_type = int
            elif prop_def.get("type") == "number":
                prop_type = float
            elif prop_def.get("type") == "boolean":
                prop_type = bool
            elif prop_def.get("type") == "array":
                prop_type = List[Any]
            
            # handle required
            is_required = prop_name in schema.get("required", [])
            default = ... if is_required else None
            
            fields[prop_name] = (prop_type, Field(default=default, description=prop_def.get("description", "")))
    
    return create_model(f"{name}Schema", **fields)

class MCPToolManager:
    def __init__(self, server_script_path: str, env: Optional[Dict[str, str]] = None):
        """
        Initialize the MCP Tool Manager.
        
        Args:
            server_script_path: Absolute path to the MCP server binary/script
            env: Environment variables for the server process
        """
        self.server_params = StdioServerParameters(
            command=server_script_path,
            args=[],
            env=env or os.environ.copy()
        )
        self.exit_stack = AsyncExitStack()
        self.session: Optional[ClientSession] = None
        self._tools: List[StructuredTool] = []

    async def connect(self):
        """Connect to the MCP server via Stdio."""
        read, write = await self.exit_stack.enter_async_context(
            stdio_client(self.server_params)
        )
        self.session = await self.exit_stack.enter_async_context(
            ClientSession(read, write)
        )
        await self.session.initialize()
        
    async def list_tools(self) -> List[StructuredTool]:
        """
        Fetch tools from MCP server and convert to LangChain StructuredTools.
        """
        if not self.session:
            raise RuntimeError("MCP Client not connected. Call connect() first.")

        result = await self.session.list_tools()
        self._tools = []

        for tool in result.tools:
            async def _tool_wrapper(**kwargs):
                if not self.session:
                    raise RuntimeError("Session disconnected")
                return await self.session.call_tool(tool.name, arguments=kwargs)

            # Generate Pydantic schema from tool.inputSchema
            args_schema = _json_schema_to_pydantic(tool.name, tool.inputSchema)
            
            lc_tool = StructuredTool.from_function(
                func=None,
                coroutine=_tool_wrapper,
                name=tool.name,
                description=tool.description or "",
                args_schema=args_schema
            )
            self._tools.append(lc_tool)
            
        return self._tools

    async def close(self):
        await self.exit_stack.aclose()

# Helper to get the absolute path of the kite binary
def get_kite_mcp_path() -> str:
    # Assuming the binary is in the workspace root under kite-mcp-server/kite-mcp-server
    cwd = os.getcwd()
    return os.path.join(cwd, "kite-mcp-server", "kite-mcp-server")

