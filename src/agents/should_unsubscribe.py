from typing import Dict, Any, Optional
import json

from src.agents.base import BaseAgent, AgentThought, AgentAction, AgentObservation
from src.models.registry import get_model_for_agent
from src.schemas.base import ToolResult
from src.schemas.email import Email
from src.schemas.classification import ClassificationResult, SenderAnalysis
from src.schemas.decision import UnsubscribeDecision, DecisionType, UserFeedback
from src.memory.preference_repository import PreferenceRepository
from src.prompts.decision import (
    DECISION_SYSTEM_PROMPT,
    DECISION_PROMPT_TEMPLATE,
    FEW_SHOT_DECISION_EXAMPLES
)
from src.utils.logging import get_logger


logger = get_logger(__name__)


class ShouldUnsubscribeAgent(BaseAgent):
    def __init__(self):
        model = get_model_for_agent("decision")
        super().__init__(
            name="ShouldUnsubscribeAgent",
            model=model,
            system_prompt=DECISION_SYSTEM_PROMPT,
            max_iterations=3
        )
        self.preference_repo = PreferenceRepository()
    
    def _generate_thought(self, context: Dict[str, Any]) -> AgentThought:
        observations = context.get("observations", [])
        
        if not observations:
            return AgentThought(
                content="I need to gather similar past decisions and user preferences",
                reasoning="No context has been gathered yet",
                next_action="gather_context"
            )
        
        if len(observations) == 1:
            return AgentThought(
                content="I have context, now I'll make a decision using the LLM",
                reasoning="Context gathered, ready for decision",
                next_action="make_decision"
            )
        
        last_observation = observations[-1]
        if last_observation.tool_result.success:
            return AgentThought(
                content="Decision made successfully",
                reasoning="Decision complete with reasoning",
                next_action="complete"
            )
        else:
            return AgentThought(
                content="Decision making failed, will use fallback logic",
                reasoning=f"Error: {last_observation.tool_result.error}",
                next_action="fallback_decision"
            )
    
    def _select_action(self, thought: AgentThought, context: Dict[str, Any]) -> Optional[AgentAction]:
        if thought.next_action == "complete":
            context["final_result"] = self._extract_final_result(context)
            return None
        
        if thought.next_action == "gather_context":
            email = context["input"]["email"]
            classification = context["input"].get("classification")
            sender_analysis = context["input"].get("sender_analysis")
            
            return AgentAction(
                tool_name="gather_decision_context",
                parameters={
                    "email": email,
                    "classification": classification,
                    "sender_analysis": sender_analysis
                },
                reasoning="Gathering similar decisions and user preferences from vector memory"
            )
        
        if thought.next_action == "make_decision":
            decision_context = context["decision_context"]
            
            return AgentAction(
                tool_name="llm_decide",
                parameters=decision_context,
                reasoning="Using LLM with full context to make informed decision"
            )
        
        if thought.next_action == "fallback_decision":
            decision_context = context["decision_context"]
            
            return AgentAction(
                tool_name="rule_based_decide",
                parameters=decision_context,
                reasoning="Using rule-based fallback logic"
            )
        
        return None
    
    def _execute_action(self, action: AgentAction) -> ToolResult:
        import time
        start_time = time.time()
        
        try:
            if action.tool_name == "gather_decision_context":
                result = self._gather_context(
                    action.parameters["email"],
                    action.parameters.get("classification"),
                    action.parameters.get("sender_analysis")
                )
                
                return ToolResult(
                    tool_name=action.tool_name,
                    success=True,
                    result=result,
                    execution_time=time.time() - start_time
                )
            
            elif action.tool_name == "llm_decide":
                result = self._decide_with_llm(action.parameters)
                
                return ToolResult(
                    tool_name=action.tool_name,
                    success=True,
                    result=result,
                    execution_time=time.time() - start_time
                )
            
            elif action.tool_name == "rule_based_decide":
                result = self._decide_with_rules(action.parameters)
                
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
            logger.error("decision_action_failed", action=action.tool_name, error=str(e))
            return ToolResult(
                tool_name=action.tool_name,
                success=False,
                result=None,
                error=str(e),
                execution_time=time.time() - start_time
            )
    
    def _gather_context(
        self,
        email: Email,
        classification: Optional[Dict[str, Any]],
        sender_analysis: Optional[Dict[str, Any]]
    ) -> Dict[str, Any]:
        email_context = f"Email from {email.sender_email} about: {email.subject}. "
        if classification:
            email_context += f"Category: {classification['category']}. "
        
        similar_decisions = self.preference_repo.find_similar_decisions(
            email_context=email_context,
            top_k=5
        )
        
        preference_query = f"{email.subject}. {email.body_text[:200]}"
        similar_preferences = self.preference_repo.find_similar_preferences(
            query=preference_query,
            top_k=5
        )
        
        return {
            "email": email.dict(),
            "classification": classification,
            "sender_analysis": sender_analysis,
            "similar_decisions": similar_decisions,
            "similar_preferences": similar_preferences
        }
    
    def _decide_with_llm(self, context: Dict[str, Any]) -> Dict[str, Any]:
        email_data = context["email"]
        classification = context.get("classification", {})
        sender_analysis = context.get("sender_analysis", {})
        similar_decisions = context.get("similar_decisions", [])
        similar_preferences = context.get("similar_preferences", [])
        
        profile = sender_analysis.get("profile", {}) if sender_analysis else {}
        
        similar_decisions_text = "No similar past decisions found."
        if similar_decisions:
            similar_decisions_text = "\n".join([
                f"- {d['metadata'].get('original_decision', 'N/A')} (similarity: {d['similarity']:.2f})"
                for d in similar_decisions[:3]
            ])
        
        preferences_text = "No specific user preferences found."
        if similar_preferences:
            preferences_text = "\n".join([
                f"- {p['metadata'].get('preference_type', 'N/A')}: {p['content'][:100]}..."
                for p in similar_preferences[:3]
            ])
        
        prompt = DECISION_PROMPT_TEMPLATE.format(
            sender_name=email_data.get("from_address", {}).get("name", "Unknown"),
            sender_email=email_data.get("from_address", {}).get("email", "Unknown"),
            subject=email_data.get("subject", ""),
            category=classification.get("category", "unknown"),
            is_marketing=classification.get("is_marketing", False),
            is_automated=classification.get("is_automated", False),
            total_emails=profile.get("total_emails", 1),
            read_rate=profile.get("read_rate", 0.0) if profile else 0.0,
            frequency_per_week=profile.get("pattern", {}).get("frequency_per_week", 0.0) if profile else 0.0,
            engagement_score=profile.get("engagement_score", 0.0) if profile else 0.0,
            unsubscribe_available=profile.get("unsubscribe_available", False) if profile else False,
            similar_decisions=similar_decisions_text,
            user_preferences=preferences_text,
            body_preview=email_data.get("body_text", "")[:300]
        )
        
        messages = [
            {"role": "system", "content": DECISION_SYSTEM_PROMPT},
            {"role": "user", "content": prompt}
        ]
        
        response = self.model.chat(messages, temperature=0.2)
        
        try:
            decision_data = json.loads(response)
        except json.JSONDecodeError:
            import re
            json_match = re.search(r'\{.*\}', response, re.DOTALL)
            if json_match:
                decision_data = json.loads(json_match.group())
            else:
                raise ValueError("Could not parse LLM response as JSON")
        
        # Handle case-insensitive decision type from LLM
        decision_str = decision_data["decision"].lower()
        
        return UnsubscribeDecision(
            email_id=email_data["id"],
            sender_email=email_data.get("from_address", {}).get("email", ""),
            decision=DecisionType(decision_str),
            confidence=decision_data["confidence"],
            reasoning=decision_data["reasoning"],
            supporting_evidence=decision_data.get("supporting_evidence", []),
            similar_decisions=similar_decisions,
            requires_human_review=decision_data.get("requires_human_review", False)
        ).dict()
    
    def _decide_with_rules(self, context: Dict[str, Any]) -> Dict[str, Any]:
        email_data = context["email"]
        classification = context.get("classification", {})
        sender_analysis = context.get("sender_analysis", {})
        
        profile = sender_analysis.get("profile", {}) if sender_analysis else {}
        
        decision = DecisionType.REVIEW
        confidence = 0.5
        reasoning = "Rule-based fallback decision"
        evidence = []
        
        engagement_score = profile.get("engagement_score", 0.0) if profile else 0.0
        frequency = profile.get("pattern", {}).get("frequency_per_week", 0.0) if profile else 0.0
        is_marketing = classification.get("is_marketing", False)
        
        if engagement_score < 0.2 and frequency > 3 and is_marketing:
            decision = DecisionType.UNSUBSCRIBE
            confidence = 0.7
            reasoning = "Low engagement, high frequency marketing email"
            evidence = ["Low engagement score", "High frequency", "Marketing content"]
        elif engagement_score > 0.6:
            decision = DecisionType.KEEP
            confidence = 0.7
            reasoning = "High engagement indicates value"
            evidence = ["High engagement score"]
        elif not is_marketing:
            decision = DecisionType.KEEP
            confidence = 0.6
            reasoning = "Non-marketing email, likely important"
            evidence = ["Not marketing content"]
        
        return UnsubscribeDecision(
            email_id=email_data["id"],
            sender_email=email_data.get("from_address", {}).get("email", ""),
            decision=decision,
            confidence=confidence,
            reasoning=reasoning,
            supporting_evidence=evidence,
            requires_human_review=(confidence < 0.6)
        ).dict()
    
    def _observe(self, tool_result: ToolResult, context: Dict[str, Any]) -> AgentObservation:
        if tool_result.success:
            if tool_result.tool_name == "gather_decision_context":
                context["decision_context"] = tool_result.result
                return AgentObservation(
                    tool_result=tool_result,
                    interpretation="Context gathered successfully"
                )
            else:
                decision = tool_result.result.get("decision", "unknown")
                confidence = tool_result.result.get("confidence", 0.0)
                return AgentObservation(
                    tool_result=tool_result,
                    interpretation=f"Decision: {decision} (confidence: {confidence:.2f})"
                )
        else:
            return AgentObservation(
                tool_result=tool_result,
                interpretation=f"Action failed: {tool_result.error}"
            )
    
    def _should_continue(self, observation: AgentObservation, iteration: int) -> bool:
        return observation.tool_result.tool_name == "gather_decision_context"
    
    def _extract_final_result(self, context: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        observations = context.get("observations", [])
        
        for obs in reversed(observations):
            if obs.tool_result.success and obs.tool_result.tool_name in ["llm_decide", "rule_based_decide"]:
                return obs.tool_result.result
        
        return None
    
    def decide(
        self,
        email: Email,
        classification: Optional[ClassificationResult] = None,
        sender_analysis: Optional[SenderAnalysis] = None
    ) -> UnsubscribeDecision:
        classification_dict = classification.dict() if classification else None
        sender_analysis_dict = sender_analysis.dict() if sender_analysis else None
        
        result = self.run({
            "email": email,
            "classification": classification_dict,
            "sender_analysis": sender_analysis_dict
        })
        
        if result["success"] and result["result"]:
            return UnsubscribeDecision(**result["result"])
        else:
            return UnsubscribeDecision(
                email_id=email.id,
                sender_email=email.sender_email,
                decision=DecisionType.REVIEW,
                confidence=0.0,
                reasoning="Decision making failed",
                requires_human_review=True
            )
    
    def provide_feedback(
        self,
        email: Email,
        original_decision: UnsubscribeDecision,
        is_correct: bool,
        user_correction: Optional[DecisionType] = None,
        feedback_text: Optional[str] = None
    ) -> UserFeedback:
        email_features = {
            "subject": email.subject,
            "sender_domain": email.from_address.email.split("@")[1] if "@" in email.from_address.email else "",
            "has_unsubscribe": email.unsubscribe_info is not None
        }
        
        feedback = self.preference_repo.add_feedback(
            email_id=email.id,
            sender_email=email.sender_email,
            original_decision=original_decision.decision,
            is_correct=is_correct,
            user_correction=user_correction,
            feedback_text=feedback_text,
            email_features=email_features
        )
        
        if not is_correct:
            self.preference_repo.learn_from_feedback(feedback, email_features)
        
        logger.info(
            "feedback_processed",
            email_id=email.id,
            is_correct=is_correct,
            learning_triggered=not is_correct
        )
        
        return feedback

