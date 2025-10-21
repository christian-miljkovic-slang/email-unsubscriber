import pytest
import time
from src.tools.factory import ToolFactory
from src.tools.base import BaseTool
from src.schemas.base import ToolResult


class MockTool:
    name = "mock_tool"
    description = "A mock tool for testing"
    
    def __init__(self, **kwargs):
        self.config = kwargs
    
    def execute(self, **kwargs):
        return ToolResult(
            tool_name=self.name,
            success=True,
            result={"message": "Mock execution"},
            execution_time=0.01
        )
    
    async def aexecute(self, **kwargs):
        return ToolResult(
            tool_name=self.name,
            success=True,
            result={"message": "Mock async execution"},
            execution_time=0.01
        )


class TestToolFactory:
    def test_register_tool(self):
        ToolFactory.register("mock_tool", MockTool)
        assert "mock_tool" in ToolFactory.list_tools()
    
    def test_create_tool_success(self):
        ToolFactory.register("mock_tool", MockTool)
        tool = ToolFactory.create("mock_tool", param1="value1")
        assert tool is not None
        assert tool.name == "mock_tool"
        assert tool.config == {"param1": "value1"}
    
    def test_create_tool_not_found(self):
        tool = ToolFactory.create("nonexistent_tool")
        assert tool is None
    
    def test_list_tools(self):
        ToolFactory._registry.clear()
        ToolFactory.register("tool1", MockTool)
        ToolFactory.register("tool2", MockTool)
        tools = ToolFactory.list_tools()
        assert len(tools) == 2
        assert "tool1" in tools
        assert "tool2" in tools
    
    def test_tool_execute(self):
        ToolFactory.register("mock_tool", MockTool)
        tool = ToolFactory.create("mock_tool")
        result = tool.execute()
        assert result.success is True
        assert result.tool_name == "mock_tool"

