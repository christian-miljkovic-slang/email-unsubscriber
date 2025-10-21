from typing import Any, Dict, Protocol
from src.schemas.base import ToolResult


class BaseTool(Protocol):
    name: str
    description: str
    
    def execute(self, **kwargs: Any) -> ToolResult:
        ...
    
    async def aexecute(self, **kwargs: Any) -> ToolResult:
        ...

