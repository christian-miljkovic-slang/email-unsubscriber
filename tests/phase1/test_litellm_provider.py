import pytest
from unittest.mock import patch, MagicMock
from src.models.litellm_provider import LiteLLMProvider


class TestLiteLLMProvider:
    @pytest.fixture
    def mock_response(self):
        mock = MagicMock()
        mock.choices = [MagicMock()]
        mock.choices[0].message.content = "Test response"
        mock.choices[0].finish_reason = "stop"
        mock.model = "test-model"
        mock.usage = MagicMock()
        mock.usage.prompt_tokens = 10
        mock.usage.completion_tokens = 20
        mock.usage.dict.return_value = {"prompt_tokens": 10, "completion_tokens": 20}
        return mock
    
    def test_provider_initialization(self):
        provider = LiteLLMProvider(model="test/model")
        assert provider.model == "test/model"
    
    @patch("src.models.litellm_provider.completion")
    def test_chat(self, mock_completion, mock_response):
        mock_completion.return_value = mock_response
        provider = LiteLLMProvider(model="test/model")
        
        messages = [{"role": "user", "content": "Hello"}]
        response = provider.chat(messages)
        
        assert response == "Test response"
        mock_completion.assert_called_once()
    
    @patch("src.models.litellm_provider.completion")
    def test_chat_with_response(self, mock_completion, mock_response):
        mock_completion.return_value = mock_response
        provider = LiteLLMProvider(model="test/model")
        
        messages = [{"role": "user", "content": "Hello"}]
        response = provider.chat_with_response(messages)
        
        assert response["content"] == "Test response"
        assert response["model"] == "test-model"
        assert response["usage"]["prompt_tokens"] == 10
        assert response["finish_reason"] == "stop"
    
    @pytest.mark.asyncio
    @patch("src.models.litellm_provider.acompletion")
    async def test_achat(self, mock_acompletion, mock_response):
        mock_acompletion.return_value = mock_response
        provider = LiteLLMProvider(model="test/model")
        
        messages = [{"role": "user", "content": "Hello"}]
        response = await provider.achat(messages)
        
        assert response == "Test response"
        mock_acompletion.assert_called_once()

