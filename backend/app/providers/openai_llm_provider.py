import json
from typing import TypeVar
from pydantic import BaseModel, ValidationError
from app.core.config import get_settings
from app.providers.llm_base import LLMProvider, strip_json_fences

T = TypeVar("T", bound=BaseModel)


class OpenAILLMProvider(LLMProvider):
    """OpenAI API provider behind the shared LLMProvider interface."""

    def __init__(self, api_key: str | None = None, model: str | None = None):
        settings = get_settings()
        self.api_key = api_key or settings.OPENAI_API_KEY
        self.model = model or settings.OPENAI_LLM_MODEL
        if not self.api_key:
            raise ValueError("OPENAI_API_KEY is required for OpenAILLMProvider")

    async def generate_json(
        self, prompt: str, schema: type[T], retries: int = 2
    ) -> T:
        from openai import AsyncOpenAI

        client = AsyncOpenAI(api_key=self.api_key)
        last_error: Exception | None = None
        current_prompt = prompt

        for _ in range(retries + 1):
            resp = await client.chat.completions.create(
                model=self.model,
                temperature=0.1,
                response_format={"type": "json_object"},
                messages=[
                    {"role": "system", "content": "Return strict JSON only."},
                    {"role": "user", "content": current_prompt},
                ],
            )
            raw_text = resp.choices[0].message.content or "{}"
            cleaned = strip_json_fences(raw_text)
            try:
                data = json.loads(cleaned)
                return schema.model_validate(data)
            except (json.JSONDecodeError, ValidationError) as exc:
                last_error = exc
                current_prompt = (
                    f"{prompt}\n\nPrevious output failed validation ({exc}). Return valid JSON only."
                )

        raise ValueError(f"OpenAI output failed validation after {retries + 1} attempts: {last_error}")
