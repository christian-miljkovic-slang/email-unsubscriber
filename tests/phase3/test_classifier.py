import pytest
from unittest.mock import Mock, patch
from datetime import datetime
from src.agents.classifier import ClassifierAgent
from src.schemas.email import Email, EmailAddress, UnsubscribeInfo, UnsubscribeMethod
from src.schemas.classification import EmailCategory


class TestClassifierAgent:
    @pytest.fixture
    def newsletter_email(self):
        return Email(
            id="news1",
            subject="Weekly Tech Newsletter",
            from_address=EmailAddress(email="newsletter@tech.com", name="Tech Weekly"),
            to_addresses=[EmailAddress(email="user@example.com")],
            date=datetime.now(),
            body_text="Here are this week's top tech stories...",
            unsubscribe_info=UnsubscribeInfo(
                method=UnsubscribeMethod.LINK,
                value="https://tech.com/unsubscribe",
                confidence=0.9
            )
        )
    
    @pytest.fixture
    def promotional_email(self):
        return Email(
            id="promo1",
            subject="50% Off Sale - Limited Time!",
            from_address=EmailAddress(email="sales@store.com"),
            to_addresses=[EmailAddress(email="user@example.com")],
            date=datetime.now(),
            body_text="Don't miss out! Shop now and save 50%...",
            unsubscribe_info=UnsubscribeInfo(
                method=UnsubscribeMethod.LIST_UNSUBSCRIBE,
                value="mailto:unsub@store.com",
                confidence=0.95
            )
        )
    
    @patch('src.agents.classifier.get_model_for_agent')
    def test_agent_initialization(self, mock_get_model):
        mock_model = Mock()
        mock_get_model.return_value = mock_model
        
        agent = ClassifierAgent()
        assert agent.name == "ClassifierAgent"
        assert agent.max_iterations == 2
    
    @patch('src.agents.classifier.get_model_for_agent')
    def test_rule_based_classification_newsletter(self, mock_get_model, newsletter_email):
        mock_model = Mock()
        mock_get_model.return_value = mock_model
        
        agent = ClassifierAgent()
        result = agent._classify_with_rules(newsletter_email)
        
        assert result["category"] == EmailCategory.NEWSLETTER
        assert result["is_marketing"] is True
        assert result["has_unsubscribe"] is True
    
    @patch('src.agents.classifier.get_model_for_agent')
    def test_rule_based_classification_promotional(self, mock_get_model, promotional_email):
        mock_model = Mock()
        mock_get_model.return_value = mock_model
        
        agent = ClassifierAgent()
        result = agent._classify_with_rules(promotional_email)
        
        assert result["category"] == EmailCategory.PROMOTIONAL
        assert result["is_marketing"] is True
        assert result["confidence"] > 0.7

