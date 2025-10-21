import pytest
from unittest.mock import Mock, patch
from datetime import datetime
from src.agents.should_unsubscribe import ShouldUnsubscribeAgent
from src.schemas.email import Email, EmailAddress
from src.schemas.classification import ClassificationResult, EmailCategory, SenderAnalysis, SenderProfile, SenderPattern
from src.schemas.decision import DecisionType
import tempfile
import shutil


class TestShouldUnsubscribeAgent:
    @pytest.fixture
    def temp_chroma_path(self):
        temp_dir = tempfile.mkdtemp()
        yield temp_dir
        shutil.rmtree(temp_dir, ignore_errors=True)
    
    @pytest.fixture
    def sample_email(self):
        return Email(
            id="test1",
            subject="Weekly Newsletter",
            from_address=EmailAddress(email="newsletter@example.com", name="Weekly News"),
            to_addresses=[EmailAddress(email="user@example.com")],
            date=datetime.now(),
            body_text="This week's top stories..."
        )
    
    @pytest.fixture
    def classification(self):
        return ClassificationResult(
            email_id="test1",
            category=EmailCategory.NEWSLETTER,
            confidence=0.9,
            reasoning="Newsletter pattern",
            is_marketing=True,
            is_automated=True,
            has_unsubscribe=True,
            sender_type="newsletter"
        )
    
    @pytest.fixture
    def sender_analysis(self):
        profile = SenderProfile(
            sender_email="newsletter@example.com",
            sender_domain="example.com",
            first_seen=datetime.now(),
            last_seen=datetime.now(),
            total_emails=10,
            emails_read=2,
            emails_unread=8
        )
        profile.pattern = SenderPattern(frequency_per_week=7.0)
        
        return SenderAnalysis(
            profile=profile,
            recommendation="unsubscribe",
            risk_level="high",
            reasons=["Low engagement", "High frequency"],
            confidence=0.8
        )
    
    @patch('src.agents.should_unsubscribe.get_model_for_agent')
    def test_agent_initialization(self, mock_get_model, temp_chroma_path):
        mock_model = Mock()
        mock_get_model.return_value = mock_model
        
        with patch('src.memory.vector_store.settings') as mock_settings:
            mock_settings.app.chroma_db_path = temp_chroma_path
            agent = ShouldUnsubscribeAgent()
            assert agent.name == "ShouldUnsubscribeAgent"
    
    @patch('src.agents.should_unsubscribe.get_model_for_agent')
    def test_rule_based_decision_unsubscribe(
        self,
        mock_get_model,
        sample_email,
        classification,
        sender_analysis,
        temp_chroma_path
    ):
        mock_model = Mock()
        mock_get_model.return_value = mock_model
        
        with patch('src.memory.vector_store.settings') as mock_settings:
            mock_settings.app.chroma_db_path = temp_chroma_path
            agent = ShouldUnsubscribeAgent()
            
            context = {
                "email": sample_email.model_dump(),
                "classification": classification.model_dump(),
                "sender_analysis": sender_analysis.model_dump()
            }
            
            result = agent._decide_with_rules(context)
            
            assert result["decision"] == DecisionType.UNSUBSCRIBE
            assert result["confidence"] > 0.6
    
    @patch('src.agents.should_unsubscribe.get_model_for_agent')
    def test_feedback_mechanism(
        self,
        mock_get_model,
        sample_email,
        temp_chroma_path
    ):
        mock_model = Mock()
        mock_get_model.return_value = mock_model
        
        with patch('src.memory.vector_store.settings') as mock_settings:
            mock_settings.app.chroma_db_path = temp_chroma_path
            agent = ShouldUnsubscribeAgent()
            
            from src.schemas.decision import UnsubscribeDecision
            decision = UnsubscribeDecision(
                email_id=sample_email.id,
                sender_email=sample_email.sender_email,
                decision=DecisionType.KEEP,
                confidence=0.8,
                reasoning="Test reasoning"
            )
            
            feedback = agent.provide_feedback(
                email=sample_email,
                original_decision=decision,
                is_correct=False,
                user_correction=DecisionType.UNSUBSCRIBE
            )
            
            assert feedback is not None
            assert feedback.is_correct is False
