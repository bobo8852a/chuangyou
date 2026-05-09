from __future__ import annotations

from pathlib import Path

from fastapi import APIRouter

from app.config import settings
from app.llm import get_llm_client, reset_llm_client
from app.schemas import LLMConfigRequest, LLMConfigResponse, LLMTestRequest, LLMTestResponse

router = APIRouter(prefix="/llm", tags=["LLM Configuration"])


def _save_to_env_file(key: str, value: str) -> None:
    env_path = Path(".env")
    if not env_path.exists():
        env_path.write_text(f"{key}={value}\n", encoding="utf-8")
        return

    lines = env_path.read_text(encoding="utf-8").splitlines()
    found = False
    new_lines = []
    for line in lines:
        if line.startswith(f"{key}="):
            new_lines.append(f"{key}={value}")
            found = True
        else:
            new_lines.append(line)
    if not found:
        new_lines.append(f"{key}={value}")
    env_path.write_text("\n".join(new_lines) + "\n", encoding="utf-8")


@router.get("/config", response_model=LLMConfigResponse)
async def get_llm_config() -> LLMConfigResponse:
    return LLMConfigResponse(
        provider=settings.llm_model,
        model=settings.llm_model_name,
        base_url=settings.llm_base_url,
        has_api_key=bool(settings.llm_api_key),
        max_tokens=settings.llm_max_tokens,
    )


@router.post("/config", response_model=LLMConfigResponse)
async def update_llm_config(request: LLMConfigRequest) -> LLMConfigResponse:
    if request.api_key:
        settings.llm_api_key = request.api_key
        _save_to_env_file("LLM_API_KEY", request.api_key)
    if request.base_url:
        settings.llm_base_url = request.base_url
        _save_to_env_file("LLM_BASE_URL", request.base_url)
    if request.model:
        settings.llm_model_name = request.model
        _save_to_env_file("LLM_MODEL_NAME", request.model)
    if request.max_tokens:
        settings.llm_max_tokens = request.max_tokens
        _save_to_env_file("LLM_MAX_TOKENS", str(request.max_tokens))

    reset_llm_client()

    return LLMConfigResponse(
        provider=settings.llm_model,
        model=settings.llm_model_name,
        base_url=settings.llm_base_url,
        has_api_key=bool(settings.llm_api_key),
        max_tokens=settings.llm_max_tokens,
    )


@router.post("/test", response_model=LLMTestResponse)
async def test_llm_connection(request: LLMTestRequest) -> LLMTestResponse:
    try:
        client = get_llm_client()
        response = await client.complete(
            prompt=request.test_prompt or "Hello, please respond with 'OK' to confirm connection.",
            max_tokens=50,
        )
        return LLMTestResponse(
            success=True,
            message="连接成功",
            model=response.model,
            response_preview=response.content[:200] if response.content else "",
            tokens_used=response.total_tokens,
        )
    except Exception as e:
        return LLMTestResponse(
            success=False,
            message=f"连接失败: {str(e)}",
            model="",
            response_preview="",
            tokens_used=0,
        )
