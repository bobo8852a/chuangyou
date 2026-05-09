from __future__ import annotations

from app.config import settings
from app.llm.base import BaseLLMClient, LLMConfig, LLMProvider
from app.llm.deepseek import DeepSeekClient


def create_llm_client(
    provider: LLMProvider | None = None,
    api_key: str | None = None,
    base_url: str | None = None,
    model: str | None = None,
) -> BaseLLMClient:
    provider = provider or LLMProvider(settings.llm_model)
    api_key = api_key or settings.llm_api_key
    base_url = base_url or settings.llm_base_url
    actual_model = model or settings.llm_model_name

    config = LLMConfig(
        provider=provider,
        model=actual_model,
        api_key=api_key,
        base_url=base_url,
        max_tokens=settings.llm_max_tokens,
    )

    if provider == LLMProvider.deepseek or provider == LLMProvider.doubao or provider == LLMProvider.qianwen:
        return DeepSeekClient(config)
    else:
        return DeepSeekClient(config)


_client: BaseLLMClient | None = None


def get_llm_client(reload: bool = False) -> BaseLLMClient:
    global _client
    if _client is None or reload:
        _client = create_llm_client()
    return _client


def reset_llm_client() -> None:
    global _client
    _client = None
