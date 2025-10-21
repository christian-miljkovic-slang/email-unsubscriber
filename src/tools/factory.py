from typing import Dict, Type, Optional
from src.tools.base import BaseTool
from src.utils.logging import get_logger


logger = get_logger(__name__)


class ToolFactory:
    _registry: Dict[str, Type[BaseTool]] = {}
    
    @classmethod
    def register(cls, name: str, tool_class: Type[BaseTool]) -> None:
        logger.info("tool_registered", tool_name=name, tool_class=tool_class.__name__)
        cls._registry[name] = tool_class
    
    @classmethod
    def create(cls, name: str, **kwargs) -> Optional[BaseTool]:
        tool_class = cls._registry.get(name)
        if not tool_class:
            logger.error("tool_not_found", tool_name=name)
            return None
        
        try:
            tool_instance = tool_class(**kwargs)
            logger.info("tool_created", tool_name=name)
            return tool_instance
        except Exception as e:
            logger.error(
                "tool_creation_failed",
                tool_name=name,
                error=str(e)
            )
            return None
    
    @classmethod
    def list_tools(cls) -> list[str]:
        return list(cls._registry.keys())

