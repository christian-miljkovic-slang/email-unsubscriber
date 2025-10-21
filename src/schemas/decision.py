from typing import List, Optional, Dict, Any
from datetime import datetime
from pydantic import BaseModel, Field
from enum import Enum


class DecisionType(str, Enum):
    UNSUBSCRIBE = "unsubscribe"
    KEEP = "keep"
    REVIEW = "review"
    DEFER = "defer"


class UnsubscribeDecision(BaseModel):
    email_id: str
    sender_email: str
    decision: DecisionType
    confidence: float
    reasoning: str
    supporting_evidence: List[str] = Field(default_factory=list)
    similar_decisions: List[Dict[str, Any]] = Field(default_factory=list)
    factors: Dict[str, float] = Field(default_factory=dict)
    requires_human_review: bool = False
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    metadata: Dict[str, Any] = Field(default_factory=dict)


class UserPreference(BaseModel):
    preference_id: str
    description: str
    topics: List[str] = Field(default_factory=list)
    keywords: List[str] = Field(default_factory=list)
    sender_patterns: List[str] = Field(default_factory=list)
    preference_type: str
    strength: float = 1.0
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    examples: List[Dict[str, Any]] = Field(default_factory=list)


class UserFeedback(BaseModel):
    feedback_id: str
    email_id: str
    sender_email: str
    original_decision: DecisionType
    user_correction: Optional[DecisionType] = None
    is_correct: bool
    feedback_text: Optional[str] = None
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    metadata: Dict[str, Any] = Field(default_factory=dict)

