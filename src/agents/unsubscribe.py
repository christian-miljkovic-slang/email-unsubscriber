from typing import Dict, Any, Optional

from src.agents.base import BaseAgent, AgentThought, AgentAction, AgentObservation
from src.models.anthropic_provider import AnthropicProvider
from src.schemas.base import ToolResult
from src.schemas.email import Email
from src.schemas.unsubscribe import UnsubscribeResult, UnsubscribeStatus, UnsubscribeStrategy
from src.agents.unsubscribe_strategies import UnsubscribeStrategyExecutor
from src.utils.config import settings
from src.utils.logging import get_logger


logger = get_logger(__name__)


SYSTEM_PROMPT = """You are an Unsubscribe Agent that automates the unsubscribe process for email subscriptions.

Your capabilities:
- Navigate web pages using computer-use tools
- Identify and click unsubscribe buttons/links
- Fill out unsubscribe forms
- Handle preference centers
- Detect CAPTCHAs and request human intervention
- Verify successful unsubscription

Safety first:
- Always confirm before final unsubscribe action
- Request human help for CAPTCHAs
- Take screenshots for verification
- Handle errors gracefully"""


class UnsubscribeAgent(BaseAgent):
    def __init__(self):
        model = AnthropicProvider(model=settings.models.unsubscribe_model)
        super().__init__(
            name="UnsubscribeAgent",
            model=model,
            system_prompt=SYSTEM_PROMPT,
            max_iterations=10
        )
        self.strategy_executor = UnsubscribeStrategyExecutor()
    
    def _generate_thought(self, context: Dict[str, Any]) -> AgentThought:
        observations = context.get("observations", [])
        
        if not observations:
            return AgentThought(
                content="I need to determine the unsubscribe strategy for this email",
                reasoning="No strategy has been determined yet",
                next_action="determine_strategy"
            )
        
        last_observation = observations[-1]
        
        if last_observation.tool_result.tool_name == "determine_strategy":
            return AgentThought(
                content="Strategy determined, now executing unsubscribe flow",
                reasoning="Ready to execute the unsubscribe process",
                next_action="execute_unsubscribe"
            )
        
        if last_observation.tool_result.success:
            result = last_observation.tool_result.result
            if isinstance(result, dict):
                status = result.get("status")
                if status in [UnsubscribeStatus.SUCCESS.value, UnsubscribeStatus.REQUIRES_HUMAN.value]:
                    return AgentThought(
                        content="Unsubscribe process completed",
                        reasoning=f"Status: {status}",
                        next_action="complete"
                    )
        
        return AgentThought(
            content="Unsubscribe process completed or requires attention",
            reasoning="Process finished",
            next_action="complete"
        )
    
    def _select_action(self, thought: AgentThought, context: Dict[str, Any]) -> Optional[AgentAction]:
        if thought.next_action == "complete":
            context["final_result"] = self._extract_final_result(context)
            return None
        
        if thought.next_action == "determine_strategy":
            email = context["input"]["email"]
            
            return AgentAction(
                tool_name="determine_strategy",
                parameters={"email": email},
                reasoning="Analyzing email to determine best unsubscribe approach"
            )
        
        if thought.next_action == "execute_unsubscribe":
            email = context["input"]["email"]
            dry_run = context["input"].get("dry_run", False)
            
            return AgentAction(
                tool_name="execute_unsubscribe",
                parameters={
                    "email": email,
                    "dry_run": dry_run
                },
                reasoning="Executing unsubscribe strategy"
            )
        
        return None
    
    def _execute_action(self, action: AgentAction) -> ToolResult:
        import time
        start_time = time.time()
        
        try:
            if action.tool_name == "determine_strategy":
                email = action.parameters["email"]
                result = self._analyze_unsubscribe_options(email)
                
                return ToolResult(
                    tool_name=action.tool_name,
                    success=True,
                    result=result,
                    execution_time=time.time() - start_time
                )
            
            elif action.tool_name == "execute_unsubscribe":
                email = action.parameters["email"]
                dry_run = action.parameters.get("dry_run", False)
                
                result = self.strategy_executor.execute(email, dry_run=dry_run)
                
                return ToolResult(
                    tool_name=action.tool_name,
                    success=True,
                    result=result.dict(),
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
            logger.error("unsubscribe_action_failed", action=action.tool_name, error=str(e))
            return ToolResult(
                tool_name=action.tool_name,
                success=False,
                result=None,
                error=str(e),
                execution_time=time.time() - start_time
            )
    
    def _analyze_unsubscribe_options(self, email: Email) -> Dict[str, Any]:
        if not email.unsubscribe_info:
            return {
                "has_unsubscribe": False,
                "strategy": UnsubscribeStrategy.UNKNOWN.value,
                "confidence": 0.0
            }
        
        strategy = self.strategy_executor._determine_strategy(email)
        
        return {
            "has_unsubscribe": True,
            "method": email.unsubscribe_info.method.value,
            "value": email.unsubscribe_info.value,
            "strategy": strategy.value,
            "confidence": email.unsubscribe_info.confidence
        }
    
    def _observe(self, tool_result: ToolResult, context: Dict[str, Any]) -> AgentObservation:
        if tool_result.success:
            if tool_result.tool_name == "determine_strategy":
                result = tool_result.result
                return AgentObservation(
                    tool_result=tool_result,
                    interpretation=f"Strategy: {result.get('strategy', 'unknown')}"
                )
            elif tool_result.tool_name == "execute_unsubscribe":
                result = tool_result.result
                status = result.get("status", "unknown")
                return AgentObservation(
                    tool_result=tool_result,
                    interpretation=f"Unsubscribe status: {status}"
                )
        
        return AgentObservation(
            tool_result=tool_result,
            interpretation=f"Action failed: {tool_result.error}"
        )
    
    def _should_continue(self, observation: AgentObservation, iteration: int) -> bool:
        if observation.tool_result.tool_name == "determine_strategy":
            return True
        return False
    
    def _extract_final_result(self, context: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        observations = context.get("observations", [])
        
        for obs in reversed(observations):
            if obs.tool_result.success and obs.tool_result.tool_name == "execute_unsubscribe":
                return obs.tool_result.result
        
        return None
    
    def unsubscribe(self, email: Email, dry_run: bool = False) -> UnsubscribeResult:
        result = self.run({
            "email": email,
            "dry_run": dry_run
        })
        
        if result["success"] and result["result"]:
            return UnsubscribeResult(**result["result"])
        else:
            return UnsubscribeResult(
                email_id=email.id,
                sender_email=email.sender_email,
                strategy=UnsubscribeStrategy.UNKNOWN,
                status=UnsubscribeStatus.FAILED,
                error_message="Unsubscribe process failed"
            )

