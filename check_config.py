from app.config import settings

print(f'llm_api_key: {settings.llm_api_key[:10] if settings.llm_api_key else "(empty)"}')
print(f'llm_model: {settings.llm_model}')
print(f'llm_base_url: {settings.llm_base_url}')
print(f'llm_max_tokens: {settings.llm_max_tokens}')
