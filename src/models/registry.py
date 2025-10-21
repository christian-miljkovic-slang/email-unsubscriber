from typing import Dict
from src.models.litellm_provider import LiteLLMProvider
from src.utils.config import settings


MODEL_ALIASES: Dict[str, str] = {
    "fast": "openrouter/meta-llama/llama-3.1-8b-instruct",
    "smart": "openrouter/anthropic/claude-3.5-sonnet",
    "reasoning": "openrouter/anthropic/claude-3.5-sonnet",
    "cheap": "openrouter/meta-llama/llama-3.1-8b-instruct",
    "local": "ollama/llama3",
}


def get_model_for_agent(agent_role: str) -> LiteLLMProvider:
    model_map = {
        "email_reader": settings.models.email_reader_model,
        "classifier": settings.models.classifier_model,
        "sender_profile": settings.models.sender_profile_model,
        "decision": settings.models.decision_model,
        "unsubscribe": settings.models.unsubscribe_model,
        "conversational": settings.models.conversational_model,
    }
    
    model_string = model_map.get(agent_role, settings.models.conversational_model)
    
    if model_string in MODEL_ALIASES:
        model_string = MODEL_ALIASES[model_string]
    
    return LiteLLMProvider(model=model_string)


def resolve_model_alias(model_or_alias: str) -> str:
    return MODEL_ALIASES.get(model_or_alias, model_or_alias)

