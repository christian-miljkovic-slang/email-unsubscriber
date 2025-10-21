import pytest
from unittest.mock import Mock, patch, MagicMock
from src.agents.email_reader import EmailReaderAgent
from src.schemas.email import EmailBatch, Email, EmailAddress
from src.schemas.base import ToolResult
from datetime import datetime


class TestEmailReaderAgent:
    @pytest.fixture
    def mock_email(self):
        return Email(
            id="test123",
            subject="Test Email",
            from_address=EmailAddress(email="sender@example.com", name="Sender"),
            to_addresses=[EmailAddress(email="recipient@example.com")],
            date=datetime.now(),
            body_text="Test body",
            labels=["INBOX"]
        )
    
    @pytest.fixture
    def mock_batch(self, mock_email):
        return EmailBatch(
            emails=[mock_email],
            result_size_estimate=1,
            total_processed=1
        )
    
    @patch('src.agents.email_reader.MCPClient')
    @patch('src.agents.email_reader.get_model_for_agent')
    def test_agent_initialization(self, mock_get_model, mock_mcp):
        mock_model = Mock()
        mock_get_model.return_value = mock_model
        
        agent = EmailReaderAgent()
        
        assert agent.name == "EmailReaderAgent"
        assert agent.max_iterations == 3
    
    @patch('src.agents.email_reader.get_model_for_agent')
    def test_fetch_emails_direct_mcp(self, mock_get_model, mock_batch):
        mock_model = Mock()
        mock_get_model.return_value = mock_model
        
        agent = EmailReaderAgent()
        agent.mcp_client = Mock()
        agent.mcp_client.list_emails.return_value = mock_batch
        
        batch_result = agent.mcp_client.list_emails(Mock())
        
        assert len(batch_result.emails) == 1
        assert batch_result.emails[0].id == "test123"
    
    @patch('src.agents.email_reader.get_model_for_agent')
    def test_fetch_emails_with_filters(self, mock_get_model, mock_batch):
        mock_model = Mock()
        mock_get_model.return_value = mock_model
        
        agent = EmailReaderAgent()
        agent.mcp_client = Mock()
        agent.mcp_client.list_emails.return_value = mock_batch
        
        batch = agent.fetch_emails(
            unread_only=False,
            max_results=50,
            label_ids=["INBOX", "IMPORTANT"]
        )
        
        agent.mcp_client.list_emails.assert_called_once()
        call_args = agent.mcp_client.list_emails.call_args[0][0]
        assert call_args.max_results == 50
        assert call_args.label_ids == ["INBOX", "IMPORTANT"]
