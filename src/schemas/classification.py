from typing import List, Optional, Dict, Any
from datetime import datetime
from pydantic import BaseModel, Field
from src.schemas.email import EmailCategory


class ClassificationResult(BaseModel):
    email_id: str
    category: EmailCategory
    confidence: float
    reasoning: str
    is_marketing: bool
    is_automated: bool
    has_unsubscribe: bool
    sender_type: str
    metadata: Dict[str, Any] = Field(default_factory=dict)
    timestamp: datetime = Field(default_factory=datetime.utcnow)


class SenderPattern(BaseModel):
    frequency_per_week: float = 0.0
    typical_send_times: List[int] = Field(default_factory=list)
    common_subjects: List[str] = Field(default_factory=list)
    content_topics: List[str] = Field(default_factory=list)
    engagement_indicators: Dict[str, int] = Field(default_factory=dict)


class SenderProfile(BaseModel):
    sender_email: str
    sender_domain: str
    sender_name: Optional[str] = None
    first_seen: datetime
    last_seen: datetime
    total_emails: int = 0
    emails_read: int = 0
    emails_unread: int = 0
    emails_starred: int = 0
    common_categories: List[EmailCategory] = Field(default_factory=list)
    pattern: SenderPattern = Field(default_factory=SenderPattern)
    unsubscribe_available: bool = False
    user_actions: List[str] = Field(default_factory=list)
    metadata: Dict[str, Any] = Field(default_factory=dict)
    
    @property
    def read_rate(self) -> float:
        if self.total_emails == 0:
            return 0.0
        return self.emails_read / self.total_emails
    
    @property
    def engagement_score(self) -> float:
        if self.total_emails == 0:
            return 0.0
        
        read_score = self.read_rate * 0.5
        star_score = (self.emails_starred / self.total_emails) * 0.3 if self.total_emails > 0 else 0.0
        frequency_penalty = max(0, 1 - (self.pattern.frequency_per_week / 20)) * 0.2
        
        return min(1.0, read_score + star_score + frequency_penalty)


class SenderAnalysis(BaseModel):
    profile: SenderProfile
    recommendation: str
    risk_level: str
    reasons: List[str] = Field(default_factory=list)
    confidence: float = 0.0

