import pytest
from unittest.mock import Mock, patch
from datetime import datetime
from src.agents.sender_profile import SenderProfileAgent
from src.schemas.email import Email, EmailAddress
from src.schemas.classification import ClassificationResult, EmailCategory, SenderProfile, SenderPattern


class TestSenderProfileAgent:
    @pytest.fixture
    def sample_email(self):
        return Email(
            id="test1",
            subject="Test Email",
            from_address=EmailAddress(email="sender@example.com", name="Test Sender"),
            to_addresses=[EmailAddress(email="user@example.com")],
            date=datetime.now(),
            body_text="Test body",
            is_read=True
        )
    
    @pytest.fixture
    def classification(self):
        return ClassificationResult(
            email_id="test1",
            category=EmailCategory.NEWSLETTER,
            confidence=0.9,
            reasoning="Newsletter pattern detected",
            is_marketing=True,
            is_automated=True,
            has_unsubscribe=True,
            sender_type="newsletter"
        )
    
    @pytest.fixture
    def mock_profile(self):
        profile = SenderProfile(
            sender_email="sender@example.com",
            sender_domain="example.com",
            first_seen=datetime.now(),
            last_seen=datetime.now(),
            total_emails=5,
            emails_read=4,
            emails_unread=1
        )
        profile.pattern = SenderPattern(frequency_per_week=2.0)
        return profile
    
    @patch('src.agents.sender_profile.get_model_for_agent')
    @patch('src.agents.sender_profile.SenderRepository')
    def test_agent_initialization(self, mock_repo, mock_get_model):
        mock_model = Mock()
        mock_get_model.return_value = mock_model
        
        agent = SenderProfileAgent()
        assert agent.name == "SenderProfileAgent"
    
    @patch('src.agents.sender_profile.get_model_for_agent')
    def test_analyze_sender_direct(self, mock_get_model, sample_email, classification, mock_profile):
        mock_model = Mock()
        mock_get_model.return_value = mock_model
        
        agent = SenderProfileAgent()
        agent.repository = Mock()
        agent.repository.update_profile.return_value = mock_profile
        
        result = agent._analyze_sender(sample_email, classification.model_dump())
        
        assert result is not None
        assert "recommendation" in result
        assert result["recommendation"] in ["keep", "keep_monitoring", "consider_unsubscribe", "unsubscribe"]
