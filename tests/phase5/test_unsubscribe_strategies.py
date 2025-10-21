import pytest
from unittest.mock import Mock, patch
from datetime import datetime
from src.agents.unsubscribe_strategies import UnsubscribeStrategyExecutor
from src.schemas.email import Email, EmailAddress, UnsubscribeInfo, UnsubscribeMethod
from src.schemas.unsubscribe import UnsubscribeStrategy, UnsubscribeStatus


class TestUnsubscribeStrategies:
    @pytest.fixture
    def executor(self):
        return UnsubscribeStrategyExecutor()
    
    @pytest.fixture
    def mailto_email(self):
        return Email(
            id="mailto1",
            subject="Newsletter",
            from_address=EmailAddress(email="news@example.com"),
            to_addresses=[EmailAddress(email="user@example.com")],
            date=datetime.now(),
            body_text="Newsletter content",
            unsubscribe_info=UnsubscribeInfo(
                method=UnsubscribeMethod.MAILTO,
                value="unsub@example.com",
                confidence=0.95
            )
        )
    
    @pytest.fixture
    def link_email(self):
        return Email(
            id="link1",
            subject="Promotional Email",
            from_address=EmailAddress(email="promo@example.com"),
            to_addresses=[EmailAddress(email="user@example.com")],
            date=datetime.now(),
            body_text="Promo content",
            unsubscribe_info=UnsubscribeInfo(
                method=UnsubscribeMethod.LINK,
                value="https://example.com/unsubscribe",
                confidence=0.90
            )
        )
    
    def test_determine_strategy_mailto(self, executor, mailto_email):
        strategy = executor._determine_strategy(mailto_email)
        assert strategy == UnsubscribeStrategy.MAILTO
    
    def test_determine_strategy_link(self, executor, link_email):
        strategy = executor._determine_strategy(link_email)
        assert strategy == UnsubscribeStrategy.FORM
    
    def test_dry_run_execution(self, executor, mailto_email):
        result = executor.execute(mailto_email, dry_run=True)
        
        assert result.email_id == "mailto1"
        assert result.status == UnsubscribeStatus.PENDING
        assert result.metadata.get("dry_run") is True
    
    def test_handle_mailto(self, executor, mailto_email):
        result = executor._handle_mailto(mailto_email)
        
        assert result.strategy == UnsubscribeStrategy.MAILTO
        assert result.status == UnsubscribeStatus.REQUIRES_HUMAN
        assert len(result.steps) > 0
        assert "mailto" in result.steps[0].result.lower()
    
    @patch('webbrowser.open')
    @patch('src.agents.unsubscribe_strategies.AnthropicProvider')
    def test_execute_with_computer_use_init(self, mock_anthropic, mock_browser, executor, link_email):
        link_email.unsubscribe_info.method = UnsubscribeMethod.LIST_UNSUBSCRIBE
        
        mock_model_instance = Mock()
        mock_model_instance.chat_with_computer_use.return_value = {
            "text": "Process complete",
            "stop_reason": "end_turn",
            "tool_calls": [],
            "content_blocks": []
        }
        mock_anthropic.return_value = mock_model_instance
        
        executor.computer_use_model = mock_model_instance
        
        result = executor._execute_with_computer_use(link_email, is_one_click=True)
        
        assert result.strategy == UnsubscribeStrategy.ONECLICKLINK
        assert len(result.steps) > 0
        mock_browser.assert_called_once()
    
    def test_execute_no_unsubscribe(self, executor):
        email = Email(
            id="no_unsub",
            subject="Email",
            from_address=EmailAddress(email="sender@example.com"),
            to_addresses=[EmailAddress(email="user@example.com")],
            date=datetime.now(),
            body_text="Content"
        )
        
        result = executor.execute(email)
        
        assert result.status == UnsubscribeStatus.FAILED
        assert "No unsubscribe method" in result.error_message
