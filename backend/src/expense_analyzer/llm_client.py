from __future__ import annotations

import json
from typing import Any

from openai import AsyncOpenAI

from .config import settings


class LLMClient:
    def __init__(self, base_url: str | None = None, api_key: str | None = None, model: str | None = None):
        self.base_url = (base_url or "https://api.groq.com/openai/v1").rstrip("/")
        self.api_key = api_key if api_key is not None else settings.groq_api_key
        self.model = model or settings.groq_model
        self.client = (
            AsyncOpenAI(api_key=self.api_key, base_url=self.base_url) if self.api_key else None
        )

    async def chat_json(self, system: str, user: str, timeout: float = 30.0) -> Any:
        if not self.api_key:
            raise RuntimeError("GROQ_API_KEY is not configured")
        assert self.client is not None
        response = await self.client.chat.completions.create(
            model=self.model,
            temperature=0,
            response_format={"type": "json_object"},
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
            timeout=timeout,
        )
        content = response.choices[0].message.content
        if not content:
            raise RuntimeError("Groq returned an empty response")
        return json.loads(content)
