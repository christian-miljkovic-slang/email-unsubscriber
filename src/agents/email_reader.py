from typing import Dict, Any, Optional, List
import json

from src.agents.base import BaseAgent, AgentThought, AgentAction, AgentObservation
from src.models.registry import get_model_for_agent
from src.schemas.base import ToolResult
from src.schemas.email import EmailFilter, EmailBatch, Email
from src.tools.mcp_client import MCPClient
from src.utils.logging import get_logger


logger = get_logger(__name__)


SYSTEM_PROMPT = """You are an Email Reader Agent responsible for retrieving and parsing emails from Gmail.

Your capabilities:
- Retrieve emails based on filters (unread, labels, date ranges)
- Parse email content, headers, and metadata
- Identify unsubscribe mechanisms in emails
- Extract relevant information for downstream agents

Your task is to fetch emails efficiently and provide clean, structured data."""


class EmailReaderAgent(BaseAgent):
    def __init__(self):
        model = get_model_for_agent("email_reader")
        super().__init__(
            name="EmailReaderAgent",
            model=model,
            system_prompt=SYSTEM_PROMPT,
            max_iterations=3
        )
        self.mcp_client = MCPClient()
    
    def _generate_thought(self, context: Dict[str, Any]) -> AgentThought:
        input_data = context["input"]
        observations = context.get("observations", [])
        
        if not observations:
            return AgentThought(
                content="I need to fetch emails from Gmail based on the provided filters",
                reasoning="No emails have been fetched yet",
                next_action="list_emails"
            )
        
        last_observation = observations[-1]
        if last_observation.tool_result.success:
            return AgentThought(
                content="Emails successfully fetched and parsed",
                reasoning="Email data is ready for downstream processing",
                next_action="complete"
            )
        else:
            return AgentThought(
                content="Email fetch failed, should retry or report error",
                reasoning=f"Error: {last_observation.tool_result.error}",
                next_action="retry" if len(observations) < 2 else "complete"
            )
    
    def _select_action(self, thought: AgentThought, context: Dict[str, Any]) -> Optional[AgentAction]:
        if thought.next_action == "complete":
            context["final_result"] = self._extract_final_result(context)
            return None
        
        if thought.next_action == "list_emails":
            input_data = context["input"]
            return AgentAction(
                tool_name="list_emails",
                parameters=input_data.get("filter", {}),
                reasoning="Fetching emails from Gmail via MCP client"
            )
        
        if thought.next_action == "retry":
            input_data = context["input"]
            return AgentAction(
                tool_name="list_emails",
                parameters=input_data.get("filter", {}),
                reasoning="Retrying email fetch after previous failure"
            )
        
        return None
    
    def _execute_action(self, action: AgentAction) -> ToolResult:
        import time
        start_time = time.time()
        
        try:
            if action.tool_name == "list_emails":
                filter_data = action.parameters
                email_filter = EmailFilter(**filter_data) if filter_data else EmailFilter()
                
                batch = self.mcp_client.list_emails(email_filter)
                
                return ToolResult(
                    tool_name=action.tool_name,
                    success=True,
                    result={
                        "batch": batch.dict(),
                        "email_count": len(batch.emails)
                    },
                    execution_time=time.time() - start_time
                )
            else:
                return ToolResult(
                    tool_name=action.tool_name,
                    success=False,
                    result=None,
                    error=f"Unknown tool: {action.tool_name}",
                    execution_time=time.time() - start_time
                )
        
        except Exception as e:
            logger.error("action_execution_failed", action=action.tool_name, error=str(e))
            return ToolResult(
                tool_name=action.tool_name,
                success=False,
                result=None,
                error=str(e),
                execution_time=time.time() - start_time
            )
    
    def _observe(self, tool_result: ToolResult, context: Dict[str, Any]) -> AgentObservation:
        if tool_result.success:
            email_count = tool_result.result.get("email_count", 0)
            return AgentObservation(
                tool_result=tool_result,
                interpretation=f"Successfully fetched {email_count} emails"
            )
        else:
            return AgentObservation(
                tool_result=tool_result,
                interpretation=f"Failed to fetch emails: {tool_result.error}"
            )
    
    def _should_continue(self, observation: AgentObservation, iteration: int) -> bool:
        if not observation.tool_result.success:
            return iteration < self.max_iterations - 1
        return iteration == 0  # Allow one more iteration after success to finalize result
    
    def _extract_final_result(self, context: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        observations = context.get("observations", [])
        
        for obs in reversed(observations):
            if obs.tool_result.success:
                return obs.tool_result.result
        
        return None
    
    def fetch_emails(
        self,
        unread_only: bool = True,
        max_results: int = 100,
        label_ids: Optional[List[str]] = None
    ) -> EmailBatch:
        result = self.run({
            "filter": {
                "unread_only": unread_only,
                "max_results": max_results,
                "label_ids": label_ids or ["INBOX"]
            }
        })
        
        if result["success"] and result["result"]:
            return EmailBatch(**result["result"]["batch"])
        else:
            return EmailBatch(emails=[])
    
    def __del__(self):
        if hasattr(self, 'mcp_client'):
            self.mcp_client.stop_server()

