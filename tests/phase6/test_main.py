import pytest
from unittest.mock import Mock, patch
import argparse
from src.main import run_workflow, show_status


class TestMainCLI:
    @patch('src.main.EmailUnsubscriberWorkflow')
    def test_run_workflow_success(self, mock_workflow_class):
        mock_workflow = Mock()
        mock_workflow.run.return_value = {
            "success": True,
            "emails_processed": 5,
            "decisions": {},
            "unsubscribe_results": {},
            "human_feedback_required": [],
            "errors": []
        }
        mock_workflow_class.return_value = mock_workflow
        
        args = argparse.Namespace(
            max_emails=10,
            dry_run=True,
            output=None
        )
        
        result = run_workflow(args)
        assert result == 0
    
    @patch('src.main.EmailUnsubscriberWorkflow')
    def test_run_workflow_failure(self, mock_workflow_class):
        mock_workflow = Mock()
        mock_workflow.run.return_value = {
            "success": False,
            "error": "Test error",
            "emails_processed": 0
        }
        mock_workflow_class.return_value = mock_workflow
        
        args = argparse.Namespace(
            max_emails=10,
            dry_run=True,
            output=None
        )
        
        result = run_workflow(args)
        assert result == 1
    
    def test_show_status(self):
        args = argparse.Namespace()
        result = show_status(args)
        assert result == 0

