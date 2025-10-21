import pytest
from unittest.mock import Mock, patch, MagicMock
from datetime import datetime
from src.tools.mcp_client import MCPClient
from src.schemas.email import EmailFilter, Email


class TestMCPClient:
    @pytest.fixture
    def mock_mcp_response(self):
        return {
            "messages": [
                {"id": "msg1"},
                {"id": "msg2"}
            ],
            "resultSizeEstimate": 2
        }
    
    @pytest.fixture
    def mock_email_detail(self):
        return {
            "id": "msg1",
            "threadId": "thread1",
            "snippet": "Test email snippet",
            "sizeEstimate": 1000,
            "labelIds": ["INBOX", "UNREAD"],
            "payload": {
                "headers": [
                    {"name": "From", "value": "sender@example.com"},
                    {"name": "To", "value": "recipient@example.com"},
                    {"name": "Subject", "value": "Test Subject"},
                    {"name": "Date", "value": "Mon, 1 Jan 2024 12:00:00 +0000"}
                ],
                "body": {"data": "VGVzdCBib2R5"}
            }
        }
    
    def test_mcp_client_initialization(self):
        client = MCPClient()
        assert client.server_type == "stdio"
        assert client.process is None
    
    @patch('subprocess.Popen')
    def test_start_server(self, mock_popen):
        mock_process = Mock()
        mock_popen.return_value = mock_process
        
        client = MCPClient()
        result = client.start_server()
        
        assert result is True
        assert client.process is not None
    
    @patch.object(MCPClient, 'send_request')
    @patch.object(MCPClient, 'get_email')
    def test_list_emails(self, mock_get_email, mock_send_request, mock_mcp_response):
        mock_send_request.return_value = mock_mcp_response
        mock_email = Mock(spec=Email)
        mock_get_email.return_value = mock_email
        
        client = MCPClient()
        filter = EmailFilter(max_results=10)
        
        batch = client.list_emails(filter)
        
        assert len(batch.emails) == 2
        assert batch.result_size_estimate == 2
    
    @patch.object(MCPClient, 'send_request')
    def test_get_email(self, mock_send_request, mock_email_detail):
        mock_send_request.return_value = mock_email_detail
        
        client = MCPClient()
        email = client.get_email("msg1")
        
        assert email is not None
        assert email.id == "msg1"
        assert email.subject == "Test Subject"
    
    def test_parse_email_address_with_name(self):
        client = MCPClient()
        addr = client._parse_email_address('"John Doe" <john@example.com>')
        assert addr.name == "John Doe"
        assert addr.email == "john@example.com"
    
    def test_parse_email_address_without_name(self):
        client = MCPClient()
        addr = client._parse_email_address('john@example.com')
        assert addr.email == "john@example.com"

