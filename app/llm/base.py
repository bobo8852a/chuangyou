from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from enum import StrEnum
from typing import Any


class LLMProvider(StrEnum):
    deepseek = "deepseek"
    doubao = "doubao"
    qianwen = "qianwen"
    openai = "openai"


@dataclass
class LLMConfig:
    provider: LLMProvider
    model: str
    api_key: str
    base_url: str = ""
    max_tokens: int = 4096
    temperature: float = 0.7
    timeout: int = 60


@dataclass
class LLMResponse:
    content: str
    model: str
    prompt_tokens: int = 0
    completion_tokens: int = 0
    total_tokens: int = 0
    finish_reason: str = "stop"
    extra: dict[str, Any] | None = None


@dataclass
class Message:
    role: str
    content: str

    def to_dict(self) -> dict[str, str]:
        return {"role": self.role, "content": self.content}


class BaseLLMClient(ABC):
    def __init__(self, config: LLMConfig):
        self.config = config

    @abstractmethod
    async def chat(
        self,
        messages: list[Message],
        temperature: float | None = None,
        max_tokens: int | None = None,
        **kwargs: Any,
    ) -> LLMResponse:
        pass

    @abstractmethod
    async def complete(
        self,
        prompt: str,
        temperature: float | None = None,
        max_tokens: int | None = None,
        **kwargs: Any,
    ) -> LLMResponse:
        pass

    async def rewrite(
        self,
        content: str,
        instructions: str,
        temperature: float = 0.7,
    ) -> LLMResponse:
        messages = [
            Message(role="system", content=instructions),
            Message(role="user", content=f"请根据要求改写以下内容：\n\n{content}"),
        ]
        return await self.chat(messages, temperature=temperature)

    async def analyze(
        self,
        content: str,
        analysis_type: str,
        temperature: float = 0.3,
    ) -> LLMResponse:
        messages = [
            Message(
                role="system",
                content=f"你是一个专业的内容分析助手，请对以下内容进行{analysis_type}分析。",
            ),
            Message(role="user", content=content),
        ]
        return await self.chat(messages, temperature=temperature)

    async def suggest_keywords(
        self,
        topic: str,
        platform: str,
        count: int = 10,
    ) -> LLMResponse:
        messages = [
            Message(
                role="system",
                content=f"你是一个{platform}平台的SEO专家，擅长分析热门关键词。",
            ),
            Message(
                role="user",
                content=f"请为以下主题推荐{count}个适合{platform}平台的关键词：\n{topic}\n\n请以JSON数组格式返回关键词列表。",
            ),
        ]
        return await self.chat(messages, temperature=0.5)

    async def detect_ai_content(
        self,
        content: str,
    ) -> LLMResponse:
        messages = [
            Message(
                role="system",
                content="你是一个AI内容检测专家，请分析以下内容是否由AI生成，并给出0-100的AI生成概率分数。",
            ),
            Message(
                role="user",
                content=f"请分析以下内容的AI生成概率：\n\n{content}\n\n请以JSON格式返回：{{\"score\": <0-100>, \"reasons\": [\"原因1\", \"原因2\"]}}",
            ),
        ]
        return await self.chat(messages, temperature=0.3)

    def _build_headers(self) -> dict[str, str]:
        return {
            "Authorization": f"Bearer {self.config.api_key}",
            "Content-Type": "application/json",
        }
