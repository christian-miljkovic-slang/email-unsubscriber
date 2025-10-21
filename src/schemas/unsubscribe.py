from typing import List, Optional, Dict, Any
from datetime import datetime
from pydantic import BaseModel, Field
from enum import Enum


class UnsubscribeStrategy(str, Enum):
    MAILTO = "mailto"
    ONECLICKLINK = "one_click_link"
    FORM = "form"
    PREFERENCE_CENTER = "preference_center"
    REPLY = "reply"
    MANUAL = "manual"
    UNKNOWN = "unknown"


class UnsubscribeStatus(str, Enum):
    SUCCESS = "success"
    FAILED = "failed"
    PENDING = "pending"
    REQUIRES_HUMAN = "requires_human"
    CAPTCHA_DETECTED = "captcha_detected"
    UNKNOWN_FLOW = "unknown_flow"


class UnsubscribeStep(BaseModel):
    step_number: int
    action: str
    parameters: Dict[str, Any] = Field(default_factory=dict)
    result: Optional[str] = None
    success: bool = False
    timestamp: datetime = Field(default_factory=datetime.utcnow)


class UnsubscribeResult(BaseModel):
    email_id: str
    sender_email: str
    strategy: UnsubscribeStrategy
    status: UnsubscribeStatus
    steps: List[UnsubscribeStep] = Field(default_factory=list)
    screenshot_paths: List[str] = Field(default_factory=list)
    error_message: Optional[str] = None
    requires_human_intervention: bool = False
    human_intervention_reason: Optional[str] = None
    success_indicators: List[str] = Field(default_factory=list)
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    metadata: Dict[str, Any] = Field(default_factory=dict)

