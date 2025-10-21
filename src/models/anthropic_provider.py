from typing import List, Dict, Any, Optional
import os
import anthropic
from anthropic.types import Message

from src.utils.config import settings
from src.utils.logging import get_logger, log_errors, track_performance


logger = get_logger(__name__)


class AnthropicProvider:
    def __init__(self, model: str = "claude-sonnet-4-5"):
        # Normalize model name (dots to dashes)
        self.model = model.replace(".", "-")
        self.client = anthropic.Anthropic(
            api_key=settings.litellm.anthropic_api_key or os.getenv("ANTHROPIC_API_KEY")
        )
        self.beta_version = "computer-use-2025-01-24"
    
    @track_performance
    @log_errors
    def chat(
        self,
        messages: List[Dict[str, Any]],
        system: Optional[str] = None,
        temperature: float = 1.0,
        max_tokens: int = 4096,
        tools: Optional[List[Dict[str, Any]]] = None
    ) -> str:
        api_messages = self._convert_messages(messages)
        
        kwargs = {
            "model": self.model,
            "messages": api_messages,
            "max_tokens": max_tokens,
            "temperature": temperature
        }
        
        if system:
            kwargs["system"] = system
        
        if tools:
            kwargs["tools"] = tools
        
        response = self.client.messages.create(**kwargs)
        
        return self._extract_content(response)
    
    @track_performance
    @log_errors
    def chat_with_computer_use(
        self,
        messages: List[Dict[str, Any]],
        system: Optional[str] = None,
        temperature: float = 1.0,
        max_tokens: int = 4096,
        display_width: int = 1920,
        display_height: int = 1080
    ) -> Dict[str, Any]:
        # Use tool versions compatible with claude-sonnet-4-5-20250929
        # This model supports: computer_20250124, bash_20250124, text_editor_20250728
        computer_use_tools = [
            {
                "type": "computer_20250124",
                "name": "computer",
                "display_width_px": display_width,
                "display_height_px": display_height,
                "display_number": 1
            },
            {
                "type": "text_editor_20250728",
                "name": "str_replace_based_edit_tool"  # Required name for 20250728 version
            },
            {
                "type": "bash_20250124",
                "name": "bash"
            }
        ]
        
        api_messages = self._convert_messages(messages)
        
        kwargs = {
            "model": self.model,
            "messages": api_messages,
            "max_tokens": max_tokens,
            "temperature": temperature,
            "tools": computer_use_tools,
            "betas": [self.beta_version]
        }
        
        if system:
            kwargs["system"] = system
        
        try:
            response = self.client.beta.messages.create(**kwargs)
            return self._parse_computer_use_response(response)
        except Exception as e:
            logger.error("computer_use_api_call_failed", error=str(e))
            raise
    
    def _convert_messages(self, messages: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        api_messages = []
        
        for msg in messages:
            if msg["role"] == "system":
                continue
            
            api_msg = {
                "role": msg["role"],
                "content": msg["content"]
            }
            api_messages.append(api_msg)
        
        return api_messages
    
    def _extract_content(self, response: Message) -> str:
        if response.content:
            for block in response.content:
                if hasattr(block, 'text'):
                    return block.text
        return ""
    
    def _parse_computer_use_response(self, response: Message) -> Dict[str, Any]:
        result = {
            "text": "",
            "tool_calls": [],
            "stop_reason": response.stop_reason,
            "content_blocks": []
        }
        
        for block in response.content:
            if hasattr(block, 'text'):
                result["text"] += block.text
                result["content_blocks"].append({
                    "type": "text",
                    "text": block.text
                })
            elif hasattr(block, 'type') and block.type == 'tool_use':
                tool_call_data = {
                    "id": block.id,
                    "name": block.name,
                    "input": block.input
                }
                result["tool_calls"].append(tool_call_data)
                result["content_blocks"].append({
                    "type": "tool_use",
                    "id": block.id,
                    "name": block.name,
                    "input": block.input
                })
        
        return result
