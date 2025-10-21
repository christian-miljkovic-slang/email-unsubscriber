from typing import List, Optional
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class ModelConfig(BaseSettings):
    email_reader_model: str = Field(default="openrouter/anthropic/claude-3.5-sonnet")
    classifier_model: str = Field(default="openrouter/meta-llama/llama-3.1-8b-instruct")
    sender_profile_model: str = Field(default="openrouter/meta-llama/llama-3.1-8b-instruct")
    decision_model: str = Field(default="openrouter/anthropic/claude-3.5-sonnet")
    unsubscribe_model: str = Field(default="anthropic/claude-3.5-sonnet")
    conversational_model: str = Field(default="openrouter/anthropic/claude-3.5-sonnet")
    
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        env_prefix="",
        case_sensitive=False,
        extra="ignore"
    )


class LiteLLMConfig(BaseSettings):
    openrouter_api_key: Optional[str] = Field(default=None)
    anthropic_api_key: Optional[str] = Field(default=None)
    litellm_log_level: str = Field(default="INFO")
    litellm_timeout: int = Field(default=300)
    litellm_max_retries: int = Field(default=3)
    litellm_fallback_models: str = Field(default="")
    enable_cost_tracking: bool = Field(default=True)
    
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        env_prefix="",
        case_sensitive=False,
        extra="ignore"
    )
    
    @property
    def fallback_models_list(self) -> List[str]:
        if not self.litellm_fallback_models:
            return []
        return [m.strip() for m in self.litellm_fallback_models.split(",") if m.strip()]


class MCPConfig(BaseSettings):
    mcp_server_type: str = Field(default="stdio")
    mcp_server_command: str = Field(default="node")
    mcp_server_args: str = Field(default="")
    
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        env_prefix="",
        case_sensitive=False,
        extra="ignore"
    )
    
    @property
    def server_args_list(self) -> List[str]:
        if not self.mcp_server_args:
            return []
        return [arg.strip() for arg in self.mcp_server_args.split() if arg.strip()]


class LangSmithConfig(BaseSettings):
    langsmith_tracing: bool = Field(default=False, alias="LANGSMITH_TRACING")
    langsmith_api_key: Optional[str] = Field(default=None, alias="LANGSMITH_API_KEY")
    langsmith_project: str = Field(default="email-unsubscriber", alias="LANGSMITH_PROJECT")
    langsmith_endpoint: str = Field(default="https://api.smith.langchain.com", alias="LANGSMITH_ENDPOINT")
    
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore"
    )


class AppConfig(BaseSettings):
    chroma_db_path: str = Field(default="./data/chroma")
    log_level: str = Field(default="INFO")
    log_format: str = Field(default="json")
    dry_run: bool = Field(default=False)
    
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore"
    )


class Settings:
    def __init__(self):
        self.app = AppConfig()
        self.models = ModelConfig()
        self.litellm = LiteLLMConfig()
        self.mcp = MCPConfig()
        self.langsmith = LangSmithConfig()


settings = Settings()

