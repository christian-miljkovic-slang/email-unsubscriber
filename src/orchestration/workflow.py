from typing import Dict, Any, List
from langgraph.graph import StateGraph, END
from langgraph.checkpoint.memory import MemorySaver

from src.orchestration.state import WorkflowState
# LangSmith tracing is handled automatically via environment variables
from src.agents.email_reader import EmailReaderAgent
from src.agents.classifier import ClassifierAgent
from src.agents.sender_profile import SenderProfileAgent
from src.agents.should_unsubscribe import ShouldUnsubscribeAgent
from src.agents.unsubscribe import UnsubscribeAgent
from src.schemas.email import Email
from src.schemas.classification import ClassificationResult, SenderAnalysis
from src.schemas.decision import UnsubscribeDecision, DecisionType
from src.schemas.unsubscribe import UnsubscribeResult, UnsubscribeStatus
from src.utils.config import settings
from src.utils.logging import get_logger


logger = get_logger(__name__)


class EmailUnsubscriberWorkflow:
    def __init__(self):
        self.email_reader = EmailReaderAgent()
        self.classifier = ClassifierAgent()
        self.sender_profiler = SenderProfileAgent()
        self.decision_agent = ShouldUnsubscribeAgent()
        self.unsubscribe_agent = UnsubscribeAgent()
        self.checkpointer = MemorySaver()
        
        self.workflow = self._build_workflow()
    
    def _build_workflow(self) -> StateGraph:
        workflow = StateGraph(WorkflowState)
        
        workflow.add_node("fetch_emails", self._fetch_emails_node)
        workflow.add_node("classify_email", self._classify_email_node)
        workflow.add_node("profile_sender", self._profile_sender_node)
        workflow.add_node("make_decision", self._make_decision_node)
        workflow.add_node("execute_unsubscribe", self._execute_unsubscribe_node)
        workflow.add_node("handle_review", self._handle_review_decision)
        workflow.add_node("handle_unsubscribe_result", self._handle_unsubscribe_result)
        workflow.add_node("complete_workflow", self._complete_workflow_node)
        
        workflow.set_entry_point("fetch_emails")
        
        workflow.add_conditional_edges(
            "fetch_emails",
            self._route_after_fetch,
            {
                "classify": "classify_email",
                "end": END
            }
        )
        
        workflow.add_edge("classify_email", "profile_sender")
        workflow.add_edge("profile_sender", "make_decision")
        
        # After decision, route to either unsubscribe or review
        workflow.add_conditional_edges(
            "make_decision",
            self._route_after_decision,
            {
                "unsubscribe": "execute_unsubscribe",
                "review": "handle_review"
            }
        )
        
        # After unsubscribe execution, handle completion
        workflow.add_edge("execute_unsubscribe", "handle_unsubscribe_result")
        
        # After handling unsubscribe result, route to next or complete
        workflow.add_conditional_edges(
            "handle_unsubscribe_result",
            self._route_to_next_or_complete,
            {
                "next_email": "classify_email",
                "complete": "complete_workflow"
            }
        )
        
        # After handling review, route to next or complete
        workflow.add_conditional_edges(
            "handle_review",
            self._route_to_next_or_complete,
            {
                "next_email": "classify_email",
                "complete": "complete_workflow"
            }
        )
        
        workflow.add_edge("complete_workflow", END)
        
        return workflow.compile(checkpointer=self.checkpointer)
    
    def _fetch_emails_node(self, state: WorkflowState) -> WorkflowState:
        logger.info("workflow_node_fetch_emails")
        
        try:
            batch = self.email_reader.fetch_emails(
                unread_only=True,
                max_results=state.get("workflow_metadata", {}).get("max_emails", 10)
            )
            
            state["emails"] = [email.model_dump() for email in batch.emails]
            state["current_email_index"] = 0
            
            logger.info("emails_fetched", count=len(batch.emails))
        
        except Exception as e:
            logger.error("fetch_emails_failed", error=str(e))
            state["errors"].append({
                "node": "fetch_emails",
                "error": str(e)
            })
        
        return state
    
    def _classify_email_node(self, state: WorkflowState) -> WorkflowState:
        logger.info("workflow_node_classify_email")
        
        try:
            email_data = state["emails"][state["current_email_index"]]
            email = Email(**email_data)
            
            classification = self.classifier.classify(email)
            
            state["classifications"][email.id] = classification.model_dump()
            
            logger.info("email_classified", email_id=email.id, category=classification.category.value)
        
        except Exception as e:
            logger.error("classify_email_failed", error=str(e))
            state["errors"].append({
                "node": "classify_email",
                "error": str(e)
            })
        
        return state
    
    def _profile_sender_node(self, state: WorkflowState) -> WorkflowState:
        logger.info("workflow_node_profile_sender")
        
        try:
            email_data = state["emails"][state["current_email_index"]]
            email = Email(**email_data)
            
            classification_data = state["classifications"].get(email.id)
            classification = ClassificationResult(**classification_data) if classification_data else None
            
            analysis = self.sender_profiler.analyze(email, classification)
            
            state["sender_analyses"][email.id] = analysis.model_dump()
            
            logger.info("sender_profiled", email_id=email.id, recommendation=analysis.recommendation)
        
        except Exception as e:
            logger.error("profile_sender_failed", error=str(e))
            state["errors"].append({
                "node": "profile_sender",
                "error": str(e)
            })
        
        return state
    
    def _make_decision_node(self, state: WorkflowState) -> WorkflowState:
        logger.info("workflow_node_make_decision")
        
        try:
            email_data = state["emails"][state["current_email_index"]]
            email = Email(**email_data)
            
            classification_data = state["classifications"].get(email.id)
            classification = ClassificationResult(**classification_data) if classification_data else None
            
            sender_analysis_data = state["sender_analyses"].get(email.id)
            sender_analysis = SenderAnalysis(**sender_analysis_data) if sender_analysis_data else None
            
            decision = self.decision_agent.decide(email, classification, sender_analysis)
            
            state["decisions"][email.id] = decision.model_dump()
            
            if decision.requires_human_review:
                state["human_feedback_required"].append(email.id)
            
            logger.info(
                "decision_made",
                email_id=email.id,
                decision=decision.decision.value,
                confidence=decision.confidence
            )
        
        except Exception as e:
            logger.error("make_decision_failed", error=str(e))
            state["errors"].append({
                "node": "make_decision",
                "error": str(e)
            })
        
        return state
    
    def _execute_unsubscribe_node(self, state: WorkflowState) -> WorkflowState:
        logger.info("workflow_node_execute_unsubscribe")
        
        try:
            email_data = state["emails"][state["current_email_index"]]
            email = Email(**email_data)
            
            dry_run = state.get("workflow_metadata", {}).get("dry_run", settings.app.dry_run)
            
            result = self.unsubscribe_agent.unsubscribe(email, dry_run=dry_run)
            
            state["unsubscribe_results"][email.id] = result.model_dump()
            
            if result.requires_human_intervention:
                state["human_feedback_required"].append(email.id)
            
            logger.info(
                "unsubscribe_executed",
                email_id=email.id,
                status=result.status.value,
                dry_run=dry_run
            )
        
        except Exception as e:
            logger.error("execute_unsubscribe_failed", error=str(e))
            state["errors"].append({
                "node": "execute_unsubscribe",
                "error": str(e)
            })
        
        return state
    
    def _complete_workflow_node(self, state: WorkflowState) -> WorkflowState:
        logger.info("workflow_node_complete")
        
        state["workflow_metadata"]["completed"] = True
        state["workflow_metadata"]["total_processed"] = len(state["completed_email_ids"])
        
        return state
    
    def _route_after_fetch(self, state: WorkflowState) -> str:
        if not state.get("emails") or len(state["emails"]) == 0:
            logger.info("no_emails_to_process")
            return "end"
        return "classify"
    
    def _route_after_decision(self, state: WorkflowState) -> str:
        """Pure routing function - only reads state, doesn't modify it"""
        email_data = state["emails"][state["current_email_index"]]
        email = Email(**email_data)
        
        decision_data = state["decisions"].get(email.id, {})
        decision_type = decision_data.get("decision")
        
        logger.info(
            "routing_after_decision",
            email_id=email.id,
            decision=decision_type,
            current_index=state["current_email_index"],
            total_emails=len(state["emails"])
        )
        
        if decision_type == DecisionType.UNSUBSCRIBE.value:
            return "unsubscribe"
        else:
            return "review"  # Go to review node which will increment and route
    
    def _handle_review_decision(self, state: WorkflowState) -> WorkflowState:
        """Node that handles REVIEW/KEEP decisions and advances to next email"""
        email_data = state["emails"][state["current_email_index"]]
        email = Email(**email_data)
        
        # Mark as completed
        state["completed_email_ids"].append(email.id)
        
        # Add to human feedback if review required
        decision_data = state["decisions"].get(email.id, {})
        if decision_data.get("decision") == DecisionType.REVIEW.value:
            state["human_feedback_required"].append(email.id)
        
        # Increment to next email
        state["current_email_index"] += 1
        
        logger.info(
            "review_decision_handled",
            email_id=email.id,
            next_index=state["current_email_index"],
            completed_count=len(state["completed_email_ids"])
        )
        
        return state
    
    def _route_after_unsubscribe(self, state: WorkflowState) -> str:
        """Pure routing function after unsubscribe"""
        if state["current_email_index"] < len(state["emails"]):
            return "next_email"
        else:
            return "complete"
    
    def _handle_unsubscribe_result(self, state: WorkflowState) -> WorkflowState:
        """Node that handles unsubscribe completion and advances to next email"""
        email_data = state["emails"][state["current_email_index"]]
        email = Email(**email_data)
        
        # Mark as completed
        state["completed_email_ids"].append(email.id)
        
        # Increment to next email
        state["current_email_index"] += 1
        
        logger.info(
            "unsubscribe_completed",
            email_id=email.id,
            next_index=state["current_email_index"],
            completed_count=len(state["completed_email_ids"])
        )
        
        return state
    
    def _route_to_next_or_complete(self, state: WorkflowState) -> str:
        """Pure routing function to decide next email or complete"""
        if state["current_email_index"] < len(state["emails"]):
            logger.info("routing_to_next_email", next_index=state["current_email_index"])
            return "next_email"
        else:
            logger.info("routing_to_complete")
            return "complete"
    
    def run(self, max_emails: int = 10, dry_run: bool = None, session_id: str = None) -> Dict[str, Any]:
        if dry_run is None:
            dry_run = settings.app.dry_run
        
        if session_id is None:
            from datetime import datetime
            session_id = f"workflow_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}"
        
        # Langfuse tracing is handled automatically by LiteLLM callbacks
        # No manual trace creation needed
        trace = None
        
        initial_state: WorkflowState = {
            "emails": [],
            "current_email_index": 0,
            "classifications": {},
            "sender_analyses": {},
            "decisions": {},
            "unsubscribe_results": {},
            "errors": [],
            "human_feedback_required": [],
            "completed_email_ids": [],
            "workflow_metadata": {
                "max_emails": max_emails,
                "dry_run": dry_run,
                "completed": False,
                "session_id": session_id,
                "langfuse_trace_id": trace.id if trace else None
            }
        }
        
        config = {
            "configurable": {"thread_id": "main"},
            "recursion_limit": 50  # Reasonable limit for debugging
        }
        
        try:
            final_state = self.workflow.invoke(initial_state, config)
            
            result = {
                "success": True,
                "emails_processed": len(final_state.get("completed_email_ids", [])),
                "decisions": final_state.get("decisions", {}),
                "unsubscribe_results": final_state.get("unsubscribe_results", {}),
                "human_feedback_required": final_state.get("human_feedback_required", []),
                "errors": final_state.get("errors", []),
                "session_id": session_id
            }
            
            # LangSmith traces are automatically flushed
            return result
        
        except Exception as e:
            logger.error("workflow_execution_failed", error=str(e))
            
            return {
                "success": False,
                "error": str(e),
                "emails_processed": 0,
                "session_id": session_id
            }
