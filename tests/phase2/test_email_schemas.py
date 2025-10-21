import pytest
from datetime import datetime
from src.schemas.email import (
    Email, EmailAddress, EmailCategory, UnsubscribeMethod,
    UnsubscribeInfo, EmailFilter, Thread
)


class TestEmailSchemas:
    def test_email_address_creation(self):
        addr = EmailAddress(email="test@example.com", name="Test User")
        assert addr.email == "test@example.com"
        assert addr.name == "Test User"
    
    def test_email_creation_minimal(self):
        email = Email(
            id="123",
            subject="Test",
            from_address=EmailAddress(email="from@example.com"),
            to_addresses=[EmailAddress(email="to@example.com")],
            date=datetime.now(),
            body_text="Body"
        )
        assert email.id == "123"
        assert email.subject == "Test"
        assert email.sender_email == "from@example.com"
    
    def test_email_properties(self):
        from_addr = EmailAddress(email="sender@example.com", name="Sender Name")
        email = Email(
            id="123",
            subject="Test",
            from_address=from_addr,
            to_addresses=[],
            date=datetime.now(),
            body_text="Body"
        )
        assert email.sender_email == "sender@example.com"
        assert email.sender_name == "Sender Name"
    
    def test_email_get_header(self):
        from src.schemas.email import EmailHeader
        email = Email(
            id="123",
            subject="Test",
            from_address=EmailAddress(email="test@example.com"),
            to_addresses=[],
            date=datetime.now(),
            body_text="Body",
            headers=[
                EmailHeader(name="X-Custom", value="custom-value"),
                EmailHeader(name="Reply-To", value="reply@example.com")
            ]
        )
        assert email.get_header("X-Custom") == "custom-value"
        assert email.get_header("Reply-To") == "reply@example.com"
        assert email.get_header("Not-Exist") is None
    
    def test_unsubscribe_info_creation(self):
        info = UnsubscribeInfo(
            method=UnsubscribeMethod.LINK,
            value="https://example.com/unsubscribe",
            confidence=0.9
        )
        assert info.method == UnsubscribeMethod.LINK
        assert info.value == "https://example.com/unsubscribe"
        assert info.confidence == 0.9
    
    def test_email_filter_creation(self):
        filter = EmailFilter(
            label_ids=["INBOX"],
            max_results=50,
            unread_only=True
        )
        assert filter.label_ids == ["INBOX"]
        assert filter.max_results == 50
        assert filter.unread_only is True
    
    def test_thread_creation(self):
        thread = Thread(
            id="thread123",
            subject="Thread Subject",
            message_count=5,
            last_message_date=datetime.now(),
            participants=[
                EmailAddress(email="user1@example.com"),
                EmailAddress(email="user2@example.com")
            ]
        )
        assert thread.id == "thread123"
        assert thread.message_count == 5
        assert len(thread.participants) == 2
    
    def test_email_category_enum(self):
        assert EmailCategory.NEWSLETTER == "newsletter"
        assert EmailCategory.PROMOTIONAL == "promotional"
        assert EmailCategory.PERSONAL == "personal"
    
    def test_unsubscribe_method_enum(self):
        assert UnsubscribeMethod.MAILTO == "mailto"
        assert UnsubscribeMethod.LINK == "link"
        assert UnsubscribeMethod.NONE == "none"

