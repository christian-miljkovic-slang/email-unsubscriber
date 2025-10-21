from typing import List, Dict, Any, Optional
from typing_extensions import TypedDict
from datetime import datetime

from src.schemas.email import Email
from src.schemas.classification import ClassificationResult, SenderAnalysis
from src.schemas.decision import UnsubscribeDecision
from src.schemas.unsubscribe import UnsubscribeResult


class WorkflowState(TypedDict):
    emails: List[Dict[str, Any]]
    current_email_index: int
    classifications: Dict[str, Dict[str, Any]]
    sender_analyses: Dict[str, Dict[str, Any]]
    decisions: Dict[str, Dict[str, Any]]
    unsubscribe_results: Dict[str, Dict[str, Any]]
    errors: List[Dict[str, Any]]
    human_feedback_required: List[str]
    completed_email_ids: List[str]
    workflow_metadata: Dict[str, Any]

