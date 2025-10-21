from typing import List, Dict, Any, Optional
from abc import ABC, abstractmethod
from pydantic import BaseModel

from src.models.base import BaseLLMProvider
from src.schemas.base import AgentMessage, MessageRole, ToolResult
from src.utils.logging import get_logger, log_execution, track_performance


logger = get_logger(__name__)


class AgentThought(BaseModel):
    content: str
    reasoning: str
    next_action: str


class AgentAction(BaseModel):
    tool_name: str
    parameters: Dict[str, Any]
    reasoning: str


class AgentObservation(BaseModel):
    tool_result: ToolResult
    interpretation: str


class BaseAgent(ABC):
    def __init__(
        self,
        name: str,
        model: BaseLLMProvider,
        system_prompt: str,
        max_iterations: int = 5
    ):
        self.name = name
        self.model = model
        self.system_prompt = system_prompt
        self.max_iterations = max_iterations
        self.conversation_history: List[AgentMessage] = []
        self.logger = get_logger(f"{__name__}.{name}")
    
    @abstractmethod
    def _generate_thought(self, context: Dict[str, Any]) -> AgentThought:
        pass
    
    @abstractmethod
    def _select_action(self, thought: AgentThought, context: Dict[str, Any]) -> Optional[AgentAction]:
        pass
    
    @abstractmethod
    def _execute_action(self, action: AgentAction) -> ToolResult:
        pass
    
    @abstractmethod
    def _observe(self, tool_result: ToolResult, context: Dict[str, Any]) -> AgentObservation:
        pass
    
    @abstractmethod
    def _should_continue(self, observation: AgentObservation, iteration: int) -> bool:
        pass
    
    @track_performance
    @log_execution
    def run(self, input_data: Dict[str, Any]) -> Dict[str, Any]:
        self.logger.info("agent_run_started", agent=self.name, input_keys=list(input_data.keys()))
        
        context = {
            "input": input_data,
            "observations": [],
            "final_result": None
        }
        
        for iteration in range(self.max_iterations):
            self.logger.info("react_iteration", agent=self.name, iteration=iteration)
            
            thought = self._generate_thought(context)
            self.logger.debug("agent_thought", agent=self.name, thought=thought.content)
            
            action = self._select_action(thought, context)
            
            if action is None:
                self.logger.info("agent_complete", agent=self.name, reason="no_action_selected")
                break
            
            self.logger.info("agent_action", agent=self.name, tool=action.tool_name)
            
            tool_result = self._execute_action(action)
            
            observation = self._observe(tool_result, context)
            context["observations"].append(observation)
            
            if not self._should_continue(observation, iteration):
                self.logger.info("agent_complete", agent=self.name, reason="completion_criteria_met")
                break
        
        result = self._finalize(context)
        self.logger.info("agent_run_completed", agent=self.name)
        return result
    
    def _finalize(self, context: Dict[str, Any]) -> Dict[str, Any]:
        return {
            "agent": self.name,
            "result": context.get("final_result"),
            "observations": context.get("observations", []),
            "success": context.get("final_result") is not None
        }
    
    def add_to_conversation(self, role: MessageRole, content: str, metadata: Dict[str, Any] = None) -> None:
        message = AgentMessage(
            role=role,
            content=content,
            metadata=metadata or {}
        )
        self.conversation_history.append(message)
    
    def get_conversation_context(self) -> List[Dict[str, str]]:
        return [
            {"role": msg.role.value, "content": msg.content}
            for msg in self.conversation_history
        ]
    
    def clear_conversation(self) -> None:
        self.conversation_history = []

