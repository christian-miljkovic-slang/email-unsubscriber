import pytest
from unittest.mock import Mock, patch
from datetime import datetime
from src.agents.unsubscribe import UnsubscribeAgent
from src.schemas.email import Email, EmailAddress, UnsubscribeInfo, UnsubscribeMethod
from src.schemas.unsubscribe import UnsubscribeStatus


class TestUnsubscribeAgent:
    @pytest.fixture
    def sample_email(self):
        return Email(
            id="test1",
            subject="Newsletter",
            from_address=EmailAddress(email="news@example.com"),
            to_addresses=[EmailAddress(email="user@example.com")],
            date=datetime.now(),
            body_text="Newsletter content",
            unsubscribe_info=UnsubscribeInfo(
                method=UnsubscribeMethod.LINK,
                value="https://example.com/unsubscribe",
                confidence=0.9
            )
        )
    
    @patch('src.agents.unsubscribe.AnthropicProvider')
    @patch('src.agents.unsubscribe.UnsubscribeStrategyExecutor')
    def test_agent_initialization(self, mock_executor, mock_provider):
        agent = UnsubscribeAgent()
        assert agent.name == "UnsubscribeAgent"
    
    @patch('src.agents.unsubscribe.AnthropicProvider')
    @patch('src.agents.unsubscribe.UnsubscribeStrategyExecutor')
    def test_analyze_unsubscribe_options(self, mock_executor, mock_provider, sample_email):
        agent = UnsubscribeAgent()
        
        analysis = agent._analyze_unsubscribe_options(sample_email)
        
        assert analysis["has_unsubscribe"] is True
        assert "strategy" in analysis
        assert "confidence" in analysis
    
    @patch('src.agents.unsubscribe.AnthropicProvider')
    @patch('src.agents.unsubscribe.UnsubscribeStrategyExecutor')
    def test_dry_run_unsubscribe(self, mock_executor_class, mock_provider, sample_email):
        mock_executor = Mock()
        mock_result = Mock()
        mock_result.dict.return_value = {
            "email_id": "test1",
            "sender_email": "news@example.com",
            "strategy": "form",
            "status": UnsubscribeStatus.PENDING.value,
            "steps": [],
            "screenshot_paths": [],
            "requires_human_intervention": False,
            "timestamp": datetime.now().isoformat(),
            "metadata": {"dry_run": True}
        }
        mock_executor.execute.return_value = mock_result
        mock_executor_class.return_value = mock_executor
        
        agent = UnsubscribeAgent()
        result = agent.unsubscribe(sample_email, dry_run=True)
        
        assert result.email_id == "test1"

