from typing import Dict, Any, Optional
import json

from src.agents.base import BaseAgent, AgentThought, AgentAction, AgentObservation
from src.models.registry import get_model_for_agent
from src.schemas.base import ToolResult
from src.schemas.email import Email, UnsubscribeMethod
from src.schemas.classification import ClassificationResult, EmailCategory
from src.prompts.classifier import (
    CLASSIFIER_SYSTEM_PROMPT,
    CLASSIFICATION_PROMPT_TEMPLATE,
    FEW_SHOT_EXAMPLES
)
from src.utils.logging import get_logger
from src.utils.email_parser import extract_email_domain


logger = get_logger(__name__)


class ClassifierAgent(BaseAgent):
    def __init__(self):
        model = get_model_for_agent("classifier")
        super().__init__(
            name="ClassifierAgent",
            model=model,
            system_prompt=CLASSIFIER_SYSTEM_PROMPT,
            max_iterations=2
        )
    
    def _generate_thought(self, context: Dict[str, Any]) -> AgentThought:
        observations = context.get("observations", [])
        
        if not observations:
            return AgentThought(
                content="I need to analyze the email and classify it",
                reasoning="No classification has been performed yet",
                next_action="classify"
            )
        
        last_observation = observations[-1]
        if last_observation.tool_result.success:
            return AgentThought(
                content="Email successfully classified",
                reasoning="Classification complete with high confidence",
                next_action="complete"
            )
        else:
            return AgentThought(
                content="Classification failed, need to retry or use fallback",
                reasoning=f"Error: {last_observation.tool_result.error}",
                next_action="fallback" if len(observations) < 2 else "complete"
            )
    
    def _select_action(self, thought: AgentThought, context: Dict[str, Any]) -> Optional[AgentAction]:
        if thought.next_action == "complete":
            final_result = self._extract_final_result(context)
            context["final_result"] = final_result
            return None
        
        if thought.next_action == "classify":
            email = context["input"]["email"]
            return AgentAction(
                tool_name="llm_classify",
                parameters={"email": email},
                reasoning="Using LLM to classify email based on content and metadata"
            )
        
        if thought.next_action == "fallback":
            email = context["input"]["email"]
            return AgentAction(
                tool_name="rule_based_classify",
                parameters={"email": email},
                reasoning="Using rule-based fallback classification"
            )
        
        return None
    
    def _execute_action(self, action: AgentAction) -> ToolResult:
        import time
        start_time = time.time()
        
        try:
            if action.tool_name == "llm_classify":
                email = action.parameters["email"]
                result = self._classify_with_llm(email)
                
                return ToolResult(
                    tool_name=action.tool_name,
                    success=True,
                    result=result,
                    execution_time=time.time() - start_time
                )
            
            elif action.tool_name == "rule_based_classify":
                email = action.parameters["email"]
                result = self._classify_with_rules(email)
                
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
            logger.error("classification_action_failed", action=action.tool_name, error=str(e))
            return ToolResult(
                tool_name=action.tool_name,
                success=False,
                result=None,
                error=str(e),
                execution_time=time.time() - start_time
            )
    
    def _classify_with_llm(self, email: Email) -> Dict[str, Any]:
        domain = extract_email_domain(email.sender_email)
        has_unsubscribe = email.unsubscribe_info and email.unsubscribe_info.method != UnsubscribeMethod.NONE
        
        prompt = CLASSIFICATION_PROMPT_TEMPLATE.format(
            subject=email.subject,
            from_name=email.sender_name,
            from_email=email.sender_email,
            domain=domain,
            date=email.date.isoformat(),
            has_unsubscribe=has_unsubscribe,
            body_preview=email.body_text[:500],
            list_unsubscribe=email.get_header("List-Unsubscribe") or "None",
            auto_submitted=email.get_header("Auto-Submitted") or "None"
        )
        
        messages = [
            {"role": "system", "content": CLASSIFIER_SYSTEM_PROMPT},
            {"role": "user", "content": prompt}
        ]
        
        response = self.model.chat(messages, temperature=0.3)
        
        try:
            classification_data = json.loads(response)
        except json.JSONDecodeError:
            import re
            json_match = re.search(r'\{.*\}', response, re.DOTALL)
            if json_match:
                classification_data = json.loads(json_match.group())
            else:
                raise ValueError("Could not parse LLM response as JSON")
        
        return ClassificationResult(
            email_id=email.id,
            category=EmailCategory(classification_data["category"]),
            confidence=classification_data["confidence"],
            reasoning=classification_data["reasoning"],
            is_marketing=classification_data["is_marketing"],
            is_automated=classification_data["is_automated"],
            has_unsubscribe=bool(has_unsubscribe),
            sender_type=classification_data["sender_type"]
        ).dict()
    
    def _classify_with_rules(self, email: Email) -> Dict[str, Any]:
        has_unsubscribe = email.unsubscribe_info and email.unsubscribe_info.method != UnsubscribeMethod.NONE
        
        category = EmailCategory.UNKNOWN
        is_marketing = False
        is_automated = False
        sender_type = "unknown"
        confidence = 0.5
        reasoning = "Rule-based classification"
        
        subject_lower = email.subject.lower()
        body_lower = email.body_text.lower()
        
        if has_unsubscribe:
            is_automated = True
            if any(word in subject_lower for word in ["newsletter", "digest", "weekly", "monthly"]):
                category = EmailCategory.NEWSLETTER
                is_marketing = True
                sender_type = "newsletter"
                confidence = 0.75
                reasoning = "Has unsubscribe link and newsletter keywords"
            elif any(word in subject_lower for word in ["sale", "discount", "offer", "deal", "%", "off"]):
                category = EmailCategory.PROMOTIONAL
                is_marketing = True
                sender_type = "company"
                confidence = 0.80
                reasoning = "Promotional keywords and unsubscribe link"
        
        if "order" in subject_lower or "shipped" in subject_lower or "invoice" in subject_lower:
            category = EmailCategory.TRANSACTIONAL
            is_marketing = False
            is_automated = True
            sender_type = "service"
            confidence = 0.70
            reasoning = "Transactional keywords detected"
        
        if category == EmailCategory.UNKNOWN:
            category = EmailCategory.NOTIFICATION
            confidence = 0.40
            reasoning = "Default classification - insufficient data"
        
        return ClassificationResult(
            email_id=email.id,
            category=category,
            confidence=confidence,
            reasoning=reasoning,
            is_marketing=is_marketing,
            is_automated=is_automated,
            has_unsubscribe=bool(has_unsubscribe),
            sender_type=sender_type
        ).dict()
    
    def _observe(self, tool_result: ToolResult, context: Dict[str, Any]) -> AgentObservation:
        if tool_result.success:
            result = tool_result.result
            return AgentObservation(
                tool_result=tool_result,
                interpretation=f"Classified as {result['category']} with {result['confidence']:.2f} confidence"
            )
        else:
            return AgentObservation(
                tool_result=tool_result,
                interpretation=f"Classification failed: {tool_result.error}"
            )
    
    def _should_continue(self, observation: AgentObservation, iteration: int) -> bool:
        # Continue if classification failed and we haven't reached max iterations
        if not observation.tool_result.success:
            return iteration < self.max_iterations - 1
        
        # If successful, we need one more iteration to set final_result
        return iteration == 0
    
    def _extract_final_result(self, context: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        observations = context.get("observations", [])
        
        for obs in reversed(observations):
            if obs.tool_result.success and obs.tool_result.result:
                return obs.tool_result.result
        
        return None
    
    def classify(self, email: Email) -> ClassificationResult:
        result = self.run({"email": email})
        
        if result["success"] and result["result"]:
            return ClassificationResult(**result["result"])
        else:
            return ClassificationResult(
                email_id=email.id,
                category=EmailCategory.UNKNOWN,
                confidence=0.0,
                reasoning="Classification failed",
                is_marketing=False,
                is_automated=False,
                has_unsubscribe=False,
                sender_type="unknown"
            )

