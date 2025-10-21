import pytest
from unittest.mock import Mock, patch, MagicMock
from datetime import datetime
from src.orchestration.workflow import EmailUnsubscriberWorkflow
from src.schemas.email import Email, EmailAddress, EmailBatch


class TestEmailUnsubscriberWorkflow:
    @pytest.fixture
    def mock_agents(self):
        with patch('src.orchestration.workflow.EmailReaderAgent') as mock_reader, \
             patch('src.orchestration.workflow.ClassifierAgent') as mock_classifier, \
             patch('src.orchestration.workflow.SenderProfileAgent') as mock_profiler, \
             patch('src.orchestration.workflow.ShouldUnsubscribeAgent') as mock_decision, \
             patch('src.orchestration.workflow.UnsubscribeAgent') as mock_unsubscribe:
            
            yield {
                "reader": mock_reader,
                "classifier": mock_classifier,
                "profiler": mock_profiler,
                "decision": mock_decision,
                "unsubscribe": mock_unsubscribe
            }
    
    @pytest.fixture
    def sample_emails(self):
        return [
            Email(
                id="email1",
                subject="Newsletter",
                from_address=EmailAddress(email="news@example.com"),
                to_addresses=[EmailAddress(email="user@example.com")],
                date=datetime.now(),
                body_text="Content"
            )
        ]
    
    def test_workflow_initialization(self, mock_agents):
        with patch('src.utils.langfuse_setup.settings') as mock_langfuse_settings:
            mock_langfuse_settings.langfuse.langfuse_enabled = False
            workflow = EmailUnsubscriberWorkflow()
            assert workflow.email_reader is not None
            assert workflow.workflow is not None
    
    @patch('src.orchestration.workflow.EmailReaderAgent')
    def test_workflow_no_emails(self, mock_reader):
        mock_batch = EmailBatch(emails=[])
        mock_reader_instance = Mock()
        mock_reader_instance.fetch_emails.return_value = mock_batch
        mock_reader.return_value = mock_reader_instance
        
        with patch('src.orchestration.workflow.ClassifierAgent'), \
             patch('src.orchestration.workflow.SenderProfileAgent'), \
             patch('src.orchestration.workflow.ShouldUnsubscribeAgent'), \
             patch('src.orchestration.workflow.UnsubscribeAgent'), \
             patch('src.utils.langfuse_setup.settings') as mock_langfuse_settings:
            
            mock_langfuse_settings.langfuse.langfuse_enabled = False
            
            workflow = EmailUnsubscriberWorkflow()
            result = workflow.run(max_emails=10, dry_run=True)
            
            assert result["success"] is True
            assert result["emails_processed"] == 0
