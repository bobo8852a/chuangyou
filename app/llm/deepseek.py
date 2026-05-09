from __future__ import annotations

import json
from typing import Any

import httpx

from app.llm.base import BaseLLMClient, LLMConfig, LLMResponse, Message


class DeepSeekClient(BaseLLMClient):
    def __init__(self, config: LLMConfig):
        super().__init__(config)
        self.base_url = config.base_url or "https://api.deepseek.com/v1"

    async def chat(
        self,
        messages: list[Message],
        temperature: float | None = None,
        max_tokens: int | None = None,
        **kwargs: Any,
    ) -> LLMResponse:
        if not self.config.api_key:
            return LLMResponse(
                content="{}",
                model=self.config.model,
                finish_reason="no_api_key",
            )
        url = f"{self.base_url}/chat/completions"
        payload = {
            "model": self.config.model,
            "messages": [m.to_dict() for m in messages],
            "temperature": temperature or self.config.temperature,
            "max_tokens": max_tokens or self.config.max_tokens,
            **kwargs,
        }

        async with httpx.AsyncClient(timeout=self.config.timeout) as client:
            response = await client.post(
                url,
                headers=self._build_headers(),
                json=payload,
            )
            response.raise_for_status()
            data = response.json()

        choice = data["choices"][0]
        usage = data.get("usage", {})

        return LLMResponse(
            content=choice["message"]["content"],
            model=data.get("model", self.config.model),
            prompt_tokens=usage.get("prompt_tokens", 0),
            completion_tokens=usage.get("completion_tokens", 0),
            total_tokens=usage.get("total_tokens", 0),
            finish_reason=choice.get("finish_reason", "stop"),
            extra={"raw_response": data},
        )

    async def complete(
        self,
        prompt: str,
        temperature: float | None = None,
        max_tokens: int | None = None,
        **kwargs: Any,
    ) -> LLMResponse:
        messages = [Message(role="user", content=prompt)]
        return await self.chat(messages, temperature, max_tokens, **kwargs)

    async def rewrite_with_rules(
        self,
        title: str,
        body: str,
        platform: str,
        content_type: str,
        issues: list[str],
        keywords: list[str] | None = None,
    ) -> LLMResponse:
        from app.llm.prompts import build_rewrite_prompt

        system_prompt, user_prompt = build_rewrite_prompt(
            title=title,
            body=body,
            platform=platform,
            content_type=content_type,
            issues=issues,
            keywords=keywords,
        )

        messages = [
            Message(role="system", content=system_prompt),
            Message(role="user", content=user_prompt),
        ]

        return await self.chat(messages, temperature=0.7)

    async def suggest_keywords_for_topic(
        self,
        topic: str,
        platform: str,
        industry: str | None = None,
        count: int = 10,
    ) -> LLMResponse:
        from app.llm.prompts import build_keyword_prompt

        system_prompt, user_prompt = build_keyword_prompt(
            topic=topic,
            platform=platform,
            industry=industry,
            count=count,
        )

        messages = [
            Message(role="system", content=system_prompt),
            Message(role="user", content=user_prompt),
        ]

        return await self.chat(messages, temperature=0.5)

    async def detect_ai_traces(
        self,
        content: str,
    ) -> LLMResponse:
        from app.llm.prompts import build_ai_detect_prompt

        system_prompt, user_prompt = build_ai_detect_prompt(content)

        messages = [
            Message(role="system", content=system_prompt),
            Message(role="user", content=user_prompt),
        ]

        return await self.chat(messages, temperature=0.3)

    async def generate_structured_output(
        self,
        messages: list[Message],
        schema: dict[str, Any],
        temperature: float = 0.3,
    ) -> dict[str, Any]:
        schema_instruction = f"\n\n请严格按照以下JSON Schema格式返回结果：\n{json.dumps(schema, ensure_ascii=False, indent=2)}"
        messages[-1] = Message(
            role=messages[-1].role,
            content=messages[-1].content + schema_instruction,
        )

        response = await self.chat(messages, temperature=temperature)

        try:
            content = response.content.strip()
            if content.startswith("```json"):
                content = content[7:]
            if content.startswith("```"):
                content = content[3:]
            if content.endswith("```"):
                content = content[:-3]
            return json.loads(content.strip())
        except json.JSONDecodeError:
            return {"error": "Failed to parse JSON", "raw_content": response.content}
