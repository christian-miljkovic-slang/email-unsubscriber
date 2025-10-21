from typing import List, Optional, Dict, Any
from datetime import datetime
from pydantic import BaseModel, Field, EmailStr
from enum import Enum


class EmailCategory(str, Enum):
    NEWSLETTER = "newsletter"
    PROMOTIONAL = "promotional"
    TRANSACTIONAL = "transactional"
    PERSONAL = "personal"
    SUPPORT = "support"
    NOTIFICATION = "notification"
    UNKNOWN = "unknown"


class UnsubscribeMethod(str, Enum):
    MAILTO = "mailto"
    LINK = "link"
    LIST_UNSUBSCRIBE = "list_unsubscribe"
    PREFERENCE_CENTER = "preference_center"
    REPLY = "reply"
    NONE = "none"


class EmailAddress(BaseModel):
    name: Optional[str] = None
    email: EmailStr


class EmailAttachment(BaseModel):
    filename: str
    mime_type: str
    size: int
    attachment_id: Optional[str] = None


class EmailHeader(BaseModel):
    name: str
    value: str


class UnsubscribeInfo(BaseModel):
    method: UnsubscribeMethod
    value: str
    headers: Dict[str, str] = Field(default_factory=dict)
    links_found: List[str] = Field(default_factory=list)
    confidence: float = 0.0


class Thread(BaseModel):
    id: str
    subject: str
    participants: List[EmailAddress] = Field(default_factory=list)
    message_count: int
    last_message_date: datetime
    labels: List[str] = Field(default_factory=list)


class Email(BaseModel):
    id: str
    thread_id: Optional[str] = None
    subject: str
    from_address: EmailAddress
    to_addresses: List[EmailAddress] = Field(default_factory=list)
    cc_addresses: List[EmailAddress] = Field(default_factory=list)
    bcc_addresses: List[EmailAddress] = Field(default_factory=list)
    reply_to: Optional[EmailAddress] = None
    date: datetime
    body_text: str
    body_html: Optional[str] = None
    snippet: Optional[str] = None
    labels: List[str] = Field(default_factory=list)
    is_read: bool = False
    is_starred: bool = False
    is_important: bool = False
    has_attachments: bool = False
    attachments: List[EmailAttachment] = Field(default_factory=list)
    headers: List[EmailHeader] = Field(default_factory=list)
    unsubscribe_info: Optional[UnsubscribeInfo] = None
    size_estimate: int = 0
    internal_date: Optional[datetime] = None
    metadata: Dict[str, Any] = Field(default_factory=dict)
    
    @property
    def sender_email(self) -> str:
        return self.from_address.email
    
    @property
    def sender_name(self) -> str:
        return self.from_address.name or self.from_address.email
    
    def get_header(self, name: str) -> Optional[str]:
        for header in self.headers:
            if header.name.lower() == name.lower():
                return header.value
        return None


class EmailFilter(BaseModel):
    label_ids: List[str] = Field(default_factory=list)
    include_spam_trash: bool = False
    max_results: int = 100
    query: Optional[str] = None
    unread_only: bool = True
    after_date: Optional[datetime] = None
    before_date: Optional[datetime] = None


class EmailBatch(BaseModel):
    emails: List[Email]
    next_page_token: Optional[str] = None
    result_size_estimate: int = 0
    total_processed: int = 0

