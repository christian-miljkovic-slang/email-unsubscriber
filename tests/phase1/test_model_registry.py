import pytest
from unittest.mock import patch
from src.models.registry import get_model_for_agent, resolve_model_alias, MODEL_ALIASES


class TestModelRegistry:
    def test_resolve_model_alias_known(self):
        resolved = resolve_model_alias("fast")
        assert resolved == "openrouter/meta-llama/llama-3.1-8b-instruct"
    
    def test_resolve_model_alias_unknown(self):
        resolved = resolve_model_alias("custom/model")
        assert resolved == "custom/model"
    
    def test_get_model_for_agent_email_reader(self):
        model = get_model_for_agent("email_reader")
        assert model is not None
        assert model.model == "openrouter/anthropic/claude-3.5-sonnet"
    
    def test_get_model_for_agent_classifier(self):
        model = get_model_for_agent("classifier")
        assert model is not None
        assert model.model == "openrouter/meta-llama/llama-3.1-8b-instruct"
    
    def test_get_model_for_agent_with_alias(self):
        with patch("src.models.registry.settings") as mock_settings:
            mock_settings.models.email_reader_model = "fast"
            model = get_model_for_agent("email_reader")
            assert model.model == "openrouter/meta-llama/llama-3.1-8b-instruct"
    
    def test_model_aliases_exist(self):
        assert "fast" in MODEL_ALIASES
        assert "smart" in MODEL_ALIASES
        assert "reasoning" in MODEL_ALIASES
        assert "local" in MODEL_ALIASES

