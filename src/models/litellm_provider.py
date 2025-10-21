from typing import List, Dict, Any, Optional
import os

# Import configuration
from src.utils.config import settings

# Set LangSmith environment variables if enabled
# LangSmith will automatically trace LangGraph and LangChain calls
if settings.langsmith.langsmith_tracing:
    os.environ["LANGSMITH_TRACING"] = "true"
    os.environ["LANGSMITH_API_KEY"] = settings.langsmith.langsmith_api_key or ""
    os.environ["LANGSMITH_PROJECT"] = settings.langsmith.langsmith_project
    os.environ["LANGSMITH_ENDPOINT"] = settings.langsmith.langsmith_endpoint

# Now import litellm
import litellm
from litellm import completion, acompletion

from src.utils.logging import get_logger, log_execution, log_errors, track_performance


logger = get_logger(__name__)

if settings.langsmith.langsmith_tracing:
    logger.info("langsmith_tracing_enabled", project=settings.langsmith.langsmith_project)


class LiteLLMProvider:
    def __init__(self, model: str):
        self.model = model
        self._configure_litellm()
    
    def _configure_litellm(self) -> None:
        litellm.set_verbose = settings.litellm.litellm_log_level == "DEBUG"
        litellm.drop_params = True
        litellm.request_timeout = settings.litellm.litellm_timeout
        
        if settings.litellm.openrouter_api_key:
            os.environ["OPENROUTER_API_KEY"] = settings.litellm.openrouter_api_key
        if settings.litellm.anthropic_api_key:
            os.environ["ANTHROPIC_API_KEY"] = settings.litellm.anthropic_api_key
    
    @track_performance
    @log_errors
    def chat(
        self,
        messages: List[Dict[str, str]],
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
        **kwargs: Any
    ) -> str:
        response = self._make_completion_call(
            messages=messages,
            temperature=temperature,
            max_tokens=max_tokens,
            **kwargs
        )
        
        content = response.choices[0].message.content
        
        if settings.litellm.enable_cost_tracking:
            self._log_cost_info(response)
        
        return content
    
    @track_performance
    @log_errors
    def chat_with_response(
        self,
        messages: List[Dict[str, str]],
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
        **kwargs: Any
    ) -> Dict[str, Any]:
        response = self._make_completion_call(
            messages=messages,
            temperature=temperature,
            max_tokens=max_tokens,
            **kwargs
        )
        
        if settings.litellm.enable_cost_tracking:
            self._log_cost_info(response)
        
        return {
            "content": response.choices[0].message.content,
            "model": response.model,
            "usage": response.usage.dict() if response.usage else {},
            "finish_reason": response.choices[0].finish_reason
        }
    
    @track_performance
    @log_errors
    async def achat(
        self,
        messages: List[Dict[str, str]],
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
        **kwargs: Any
    ) -> str:
        response = await self._make_async_completion_call(
            messages=messages,
            temperature=temperature,
            max_tokens=max_tokens,
            **kwargs
        )
        
        content = response.choices[0].message.content
        
        if settings.litellm.enable_cost_tracking:
            self._log_cost_info(response)
        
        return content
    
    def _make_completion_call(
        self,
        messages: List[Dict[str, str]],
        temperature: float,
        max_tokens: Optional[int],
        **kwargs: Any
    ) -> Any:
        completion_kwargs = {
            "model": self.model,
            "messages": messages,
            "temperature": temperature,
            "num_retries": settings.litellm.litellm_max_retries,
            **kwargs
        }
        
        if max_tokens:
            completion_kwargs["max_tokens"] = max_tokens
        
        fallback_models = settings.litellm.fallback_models_list
        if fallback_models:
            completion_kwargs["fallbacks"] = fallback_models
        
        try:
            return completion(**completion_kwargs)
        except Exception as e:
            logger.error(
                "litellm_completion_failed",
                model=self.model,
                error=str(e)
            )
            raise
    
    async def _make_async_completion_call(
        self,
        messages: List[Dict[str, str]],
        temperature: float,
        max_tokens: Optional[int],
        **kwargs: Any
    ) -> Any:
        completion_kwargs = {
            "model": self.model,
            "messages": messages,
            "temperature": temperature,
            "num_retries": settings.litellm.litellm_max_retries,
            **kwargs
        }
        
        if max_tokens:
            completion_kwargs["max_tokens"] = max_tokens
        
        fallback_models = settings.litellm.fallback_models_list
        if fallback_models:
            completion_kwargs["fallbacks"] = fallback_models
        
        try:
            return await acompletion(**completion_kwargs)
        except Exception as e:
            logger.error(
                "litellm_async_completion_failed",
                model=self.model,
                error=str(e)
            )
            raise
    
    def _log_cost_info(self, response: Any) -> None:
        if hasattr(response, '_hidden_params') and 'response_cost' in response._hidden_params:
            cost = response._hidden_params['response_cost']
            logger.info(
                "llm_cost_tracking",
                model=self.model,
                cost=cost,
                prompt_tokens=response.usage.prompt_tokens if response.usage else 0,
                completion_tokens=response.usage.completion_tokens if response.usage else 0
            )

