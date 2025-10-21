from typing import Dict, Any, Optional

from src.agents.base import BaseAgent, AgentThought, AgentAction, AgentObservation
from src.models.registry import get_model_for_agent
from src.schemas.base import ToolResult
from src.schemas.email import Email
from src.schemas.classification import SenderProfile, SenderAnalysis, ClassificationResult
from src.memory.sender_repository import SenderRepository
from src.utils.logging import get_logger


logger = get_logger(__name__)


SYSTEM_PROMPT = """You are a Sender Profile Agent that analyzes email sender patterns and behavior.

Your responsibilities:
- Track sender history and patterns
- Calculate engagement metrics
- Identify high-frequency senders
- Assess sender reputation and trustworthiness
- Provide recommendations for handling future emails from the sender

You maintain persistent profiles and learn from user interactions."""


class SenderProfileAgent(BaseAgent):
    def __init__(self):
        model = get_model_for_agent("sender_profile")
        super().__init__(
            name="SenderProfileAgent",
            model=model,
            system_prompt=SYSTEM_PROMPT,
            max_iterations=2
        )
        self.repository = SenderRepository()
    
    def _generate_thought(self, context: Dict[str, Any]) -> AgentThought:
        observations = context.get("observations", [])
        
        if not observations:
            return AgentThought(
                content="I need to retrieve or create a sender profile",
                reasoning="No profile analysis has been performed yet",
                next_action="analyze_sender"
            )
        
        last_observation = observations[-1]
        if last_observation.tool_result.success:
            return AgentThought(
                content="Sender profile analyzed successfully",
                reasoning="Profile data is complete",
                next_action="complete"
            )
        else:
            return AgentThought(
                content="Profile analysis failed",
                reasoning=f"Error: {last_observation.tool_result.error}",
                next_action="complete"
            )
    
    def _select_action(self, thought: AgentThought, context: Dict[str, Any]) -> Optional[AgentAction]:
        if thought.next_action == "complete":
            context["final_result"] = self._extract_final_result(context)
            return None
        
        if thought.next_action == "analyze_sender":
            email = context["input"]["email"]
            classification = context["input"].get("classification")
            
            return AgentAction(
                tool_name="profile_sender",
                parameters={
                    "email": email,
                    "classification": classification
                },
                reasoning="Analyzing sender history and patterns"
            )
        
        return None
    
    def _execute_action(self, action: AgentAction) -> ToolResult:
        import time
        start_time = time.time()
        
        try:
            if action.tool_name == "profile_sender":
                email = action.parameters["email"]
                classification = action.parameters.get("classification")
                
                result = self._analyze_sender(email, classification)
                
                return ToolResult(
                    tool_name=action.tool_name,
                    success=True,
                    result=result,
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
            logger.error("sender_profile_action_failed", action=action.tool_name, error=str(e))
            return ToolResult(
                tool_name=action.tool_name,
                success=False,
                result=None,
                error=str(e),
                execution_time=time.time() - start_time
            )
    
    def _analyze_sender(self, email: Email, classification: Optional[Dict[str, Any]]) -> Dict[str, Any]:
        category = classification.get("category") if classification else None
        profile = self.repository.update_profile(email, category)
        
        recommendation = self._generate_recommendation(profile)
        risk_level = self._assess_risk(profile)
        reasons = self._generate_reasons(profile)
        confidence = self._calculate_confidence(profile)
        
        analysis = SenderAnalysis(
            profile=profile,
            recommendation=recommendation,
            risk_level=risk_level,
            reasons=reasons,
            confidence=confidence
        )
        
        return analysis.dict()
    
    def _generate_recommendation(self, profile: SenderProfile) -> str:
        if profile.total_emails < 3:
            return "keep_monitoring"
        
        if profile.engagement_score > 0.6:
            return "keep"
        elif profile.engagement_score < 0.2 and profile.pattern.frequency_per_week > 3:
            return "unsubscribe"
        elif profile.pattern.frequency_per_week > 10:
            return "consider_unsubscribe"
        else:
            return "keep_monitoring"
    
    def _assess_risk(self, profile: SenderProfile) -> str:
        if not profile.unsubscribe_available:
            return "low"
        
        if profile.engagement_score > 0.5:
            return "low"
        elif profile.pattern.frequency_per_week > 7:
            return "high"
        elif profile.pattern.frequency_per_week > 3:
            return "medium"
        else:
            return "low"
    
    def _generate_reasons(self, profile: SenderProfile) -> list:
        reasons = []
        
        if profile.engagement_score < 0.2:
            reasons.append(f"Low engagement rate ({profile.read_rate:.1%})")
        
        if profile.pattern.frequency_per_week > 5:
            reasons.append(f"High frequency ({profile.pattern.frequency_per_week:.1f} emails/week)")
        
        if profile.total_emails > 10 and profile.emails_starred == 0:
            reasons.append("Never starred emails from this sender")
        
        if profile.unsubscribe_available:
            reasons.append("Unsubscribe option available")
        
        return reasons
    
    def _calculate_confidence(self, profile: SenderProfile) -> float:
        if profile.total_emails < 3:
            return 0.3
        elif profile.total_emails < 10:
            return 0.6
        else:
            return 0.9
    
    def _observe(self, tool_result: ToolResult, context: Dict[str, Any]) -> AgentObservation:
        if tool_result.success:
            result = tool_result.result
            recommendation = result.get("recommendation", "unknown")
            return AgentObservation(
                tool_result=tool_result,
                interpretation=f"Sender analysis complete, recommendation: {recommendation}"
            )
        else:
            return AgentObservation(
                tool_result=tool_result,
                interpretation=f"Sender analysis failed: {tool_result.error}"
            )
    
    def _should_continue(self, observation: AgentObservation, iteration: int) -> bool:
        return False
    
    def _extract_final_result(self, context: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        observations = context.get("observations", [])
        
        for obs in reversed(observations):
            if obs.tool_result.success:
                return obs.tool_result.result
        
        return None
    
    def analyze(self, email: Email, classification: Optional[ClassificationResult] = None) -> SenderAnalysis:
        classification_dict = classification.dict() if classification else None
        
        result = self.run({
            "email": email,
            "classification": classification_dict
        })
        
        if result["success"] and result["result"]:
            return SenderAnalysis(**result["result"])
        else:
            profile = self.repository.get_profile(email.sender_email)
            if not profile:
                profile = self.repository.create_profile(email)
            
            return SenderAnalysis(
                profile=profile,
                recommendation="keep_monitoring",
                risk_level="unknown",
                reasons=["Analysis failed"],
                confidence=0.0
            )

