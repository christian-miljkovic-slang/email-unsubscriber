import pytest
from datetime import datetime
from src.schemas.base import (
    AgentRole, MessageRole, AgentMessage, ToolResult, 
    Email, WorkflowState
)


class TestEnums:
    def test_agent_role_values(self):
        assert AgentRole.EMAIL_READER == "email_reader"
        assert AgentRole.CLASSIFIER == "classifier"
        assert AgentRole.DECISION == "decision"
    
    def test_message_role_values(self):
        assert MessageRole.USER == "user"
        assert MessageRole.ASSISTANT == "assistant"
        assert MessageRole.SYSTEM == "system"


class TestAgentMessage:
    def test_agent_message_creation(self):
        msg = AgentMessage(role=MessageRole.USER, content="Test message")
        assert msg.role == MessageRole.USER
        assert msg.content == "Test message"
        assert isinstance(msg.timestamp, datetime)
        assert msg.metadata == {}
    
    def test_agent_message_with_metadata(self):
        msg = AgentMessage(
            role=MessageRole.ASSISTANT,
            content="Response",
            metadata={"confidence": 0.95}
        )
        assert msg.metadata["confidence"] == 0.95


class TestToolResult:
    def test_tool_result_success(self):
        result = ToolResult(
            tool_name="test_tool",
            success=True,
            result={"data": "value"},
            execution_time=0.5
        )
        assert result.success is True
        assert result.tool_name == "test_tool"
        assert result.error is None
    
    def test_tool_result_failure(self):
        result = ToolResult(
            tool_name="test_tool",
            success=False,
            result=None,
            error="Connection failed",
            execution_time=0.1
        )
        assert result.success is False
        assert result.error == "Connection failed"


class TestEmail:
    def test_email_creation(self):
        email = Email(
            id="123",
            subject="Test Subject",
            sender="John Doe",
            sender_email="john@example.com",
            recipient="me@example.com",
            date=datetime.now(),
            body_text="Hello world"
        )
        assert email.id == "123"
        assert email.subject == "Test Subject"
        assert email.is_read is False
        assert email.labels == []
    
    def test_email_with_optional_fields(self):
        email = Email(
            id="456",
            thread_id="thread-1",
            subject="Re: Test",
            sender="Jane",
            sender_email="jane@example.com",
            recipient="me@example.com",
            date=datetime.now(),
            body_text="Reply",
            body_html="<p>Reply</p>",
            labels=["INBOX", "IMPORTANT"],
            is_read=True,
            has_attachments=True
        )
        assert email.thread_id == "thread-1"
        assert email.body_html == "<p>Reply</p>"
        assert len(email.labels) == 2
        assert email.has_attachments is True


class TestWorkflowState:
    def test_workflow_state_initialization(self):
        state = WorkflowState()
        assert state.emails == []
        assert state.current_email_index == 0
        assert state.classifications == {}
        assert state.errors == []
    
    def test_workflow_state_with_data(self):
        email = Email(
            id="1",
            subject="Test",
            sender="Test",
            sender_email="test@example.com",
            recipient="me@example.com",
            date=datetime.now(),
            body_text="Test"
        )
        state = WorkflowState(
            emails=[email],
            current_email_index=0,
            classifications={"1": "newsletter"}
        )
        assert len(state.emails) == 1
        assert state.classifications["1"] == "newsletter"

