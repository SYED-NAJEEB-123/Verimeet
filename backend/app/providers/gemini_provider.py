import asyncio
import json
from typing import TypeVar
from pydantic import BaseModel, ValidationError
from app.core.config import get_settings
from app.providers.llm_base import LLMProvider, strip_json_fences

T = TypeVar("T", bound=BaseModel)


class GeminiLLMProvider(LLMProvider):
    """Google Gemini API provider with strict Pydantic retry validation."""

    def __init__(self, api_key: str | None = None, model: str | None = None):
        settings = get_settings()
        self.api_key = api_key or settings.GEMINI_API_KEY
        self.model = model or settings.GEMINI_MODEL
        if not self.api_key:
            raise ValueError("GEMINI_API_KEY is required for GeminiLLMProvider")

    async def generate_json(
        self, prompt: str, schema: type[T], retries: int = 2
    ) -> T:
        from google import genai
        from google.genai import types

        client = genai.Client(api_key=self.api_key)
        last_error: Exception | None = None
        current_prompt = prompt

        for attempt in range(retries + 1):
            def _call() -> str:
                resp = client.models.generate_content(
                    model=self.model,
                    contents=current_prompt,
                    config=types.GenerateContentConfig(
                        response_mime_type="application/json",
                        temperature=0.1,
                    ),
                )
                return resp.text or "{}"

            raw_text = await asyncio.to_thread(_call)
            cleaned = strip_json_fences(raw_text)
            try:
                data = json.loads(cleaned)
                return schema.model_validate(data)
            except (json.JSONDecodeError, ValidationError) as exc:
                last_error = exc
                current_prompt = (
                    f"{prompt}\n\nPrevious output failed JSON/schema validation ({exc}). "
                    "Return ONLY valid JSON matching the exact schema."
                )

        raise ValueError(f"Gemini output failed validation after {retries + 1} attempts: {last_error}")
