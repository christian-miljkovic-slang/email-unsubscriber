from typing import Any, Dict, List, Optional
from datetime import datetime
from enum import Enum
from pydantic import BaseModel, Field


class AgentRole(str, Enum):
    EMAIL_READER = "email_reader"
    CLASSIFIER = "classifier"
    SENDER_PROFILE = "sender_profile"
    DECISION = "decision"
    UNSUBSCRIBE = "unsubscribe"
    CONVERSATIONAL = "conversational"
    ORCHESTRATOR = "orchestrator"


class MessageRole(str, Enum):
    SYSTEM = "system"
    USER = "user"
    ASSISTANT = "assistant"
    TOOL = "tool"


class AgentMessage(BaseModel):
    role: MessageRole
    content: str
    metadata: Dict[str, Any] = Field(default_factory=dict)
    timestamp: datetime = Field(default_factory=datetime.utcnow)


class ToolResult(BaseModel):
    tool_name: str
    success: bool
    result: Any
    error: Optional[str] = None
    execution_time: float
    metadata: Dict[str, Any] = Field(default_factory=dict)


class Email(BaseModel):
    id: str
    thread_id: Optional[str] = None
    subject: str
    sender: str
    sender_email: str
    recipient: str
    date: datetime
    body_text: str
    body_html: Optional[str] = None
    labels: List[str] = Field(default_factory=list)
    is_read: bool = False
    has_attachments: bool = False
    metadata: Dict[str, Any] = Field(default_factory=dict)


class WorkflowState(BaseModel):
    emails: List[Email] = Field(default_factory=list)
    current_email_index: int = 0
    classifications: Dict[str, Any] = Field(default_factory=dict)
    sender_profiles: Dict[str, Any] = Field(default_factory=dict)
    decisions: Dict[str, Any] = Field(default_factory=dict)
    unsubscribe_results: Dict[str, Any] = Field(default_factory=dict)
    errors: List[Dict[str, Any]] = Field(default_factory=list)
    retry_counts: Dict[str, int] = Field(default_factory=dict)
    human_feedback: List[Dict[str, Any]] = Field(default_factory=list)
    metadata: Dict[str, Any] = Field(default_factory=dict)
    
    class Config:
        arbitrary_types_allowed = True

