import os
import pytest
from unittest.mock import patch
from src.utils.config import Settings, ModelConfig, LiteLLMConfig, MCPConfig, AppConfig


class TestModelConfig:
    def test_default_values(self):
        config = ModelConfig()
        assert config.email_reader_model == "openrouter/anthropic/claude-3.5-sonnet"
        assert config.classifier_model == "openrouter/meta-llama/llama-3.1-8b-instruct"
        assert config.decision_model == "openrouter/anthropic/claude-3.5-sonnet"
    
    def test_env_override(self):
        with patch.dict(os.environ, {"EMAIL_READER_MODEL": "test/model"}):
            config = ModelConfig()
            assert config.email_reader_model == "test/model"


class TestLiteLLMConfig:
    def test_default_values(self):
        config = LiteLLMConfig()
        assert config.litellm_timeout == 300
        assert config.litellm_max_retries == 3
        assert config.enable_cost_tracking is True
    
    def test_fallback_models_list_empty(self):
        config = LiteLLMConfig()
        assert config.fallback_models_list == []
    
    def test_fallback_models_list_parsing(self):
        with patch.dict(os.environ, {"LITELLM_FALLBACK_MODELS": "model1, model2, model3"}):
            config = LiteLLMConfig()
            assert config.fallback_models_list == ["model1", "model2", "model3"]


class TestMCPConfig:
    def test_default_values(self):
        config = MCPConfig()
        assert config.mcp_server_type == "stdio"
        assert config.mcp_server_command == "node"
    
    def test_server_args_list_parsing(self):
        with patch.dict(os.environ, {"MCP_SERVER_ARGS": "/path/to/script arg1 arg2"}):
            config = MCPConfig()
            assert config.server_args_list == ["/path/to/script", "arg1", "arg2"]


class TestAppConfig:
    def test_default_values(self):
        config = AppConfig()
        assert config.chroma_db_path == "./data/chroma"
        assert config.log_level == "INFO"
        assert config.dry_run is False


class TestSettings:
    def test_settings_initialization(self):
        settings = Settings()
        assert isinstance(settings.app, AppConfig)
        assert isinstance(settings.models, ModelConfig)
        assert isinstance(settings.litellm, LiteLLMConfig)
        assert isinstance(settings.mcp, MCPConfig)

