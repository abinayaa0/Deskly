from typing import Dict, Any, List, Callable
import inspect
import asyncio

class Tool:
    def __init__(self, name: str, description: str, func: Callable, parameters: Dict[str, Any]):
        self.name = name
        self.description = description
        self.func = func
        self.parameters = parameters

    async def execute(self, **kwargs) -> Any:
        import functools
        if inspect.iscoroutinefunction(self.func):
            return await self.func(**kwargs)
        else:
            return await asyncio.get_event_loop().run_in_executor(None, functools.partial(self.func, **kwargs))

class ToolRegistry:
    def __init__(self):
        self.tools: Dict[str, Tool] = {}

    def register_tool(self, tool: Tool):
        self.tools[tool.name] = tool

    def get_tool(self, name: str) -> Tool:
        return self.tools.get(name)

    def list_tools(self) -> List[str]:
        return list(self.tools.keys())

    def get_tools(self) -> List[Tool]:
        return list(self.tools.values())

    def validate_parameters(self, tool_name: str, params: Dict[str, Any]) -> bool:
        tool = self.get_tool(tool_name)
        if not tool:
            return False

        required_params = [p for p in tool.parameters if tool.parameters[p].get("required", False)]
        for param in required_params:
            if param not in params:
                return False

        return True

    async def execute_tool(self, tool_name: str, **kwargs) -> Any:
        tool = self.get_tool(tool_name)
        if not tool:
            raise ValueError(f"Tool {tool_name} not found")

        if not self.validate_parameters(tool_name, kwargs):
            raise ValueError(f"Invalid parameters for tool {tool_name}")

        try:
            return await tool.execute(**kwargs)
        except Exception as e:
            # Log error and retry logic could be added here
            raise e

# Example tool registration
def create_tool(name: str, description: str, func: Callable, parameters: Dict[str, Any]) -> Tool:
    return Tool(name, description, func, parameters)
