from typing import Sequence
from app.core.prompts import load_prompt
from app.providers.factory import get_llm_provider
from app.providers.llm_base import LLMProvider
from app.schemas.extraction import ExtractionPayload


def format_segments_for_prompt(segments: Sequence[object]) -> str:
    lines = []
    for seg in segments:
        idx = getattr(seg, "segment_index", 0)
        start = float(getattr(seg, "start_time", 0.0))
        end = float(getattr(seg, "end_time", 0.0))
        speaker = getattr(seg, "speaker", "Speaker")
        text = getattr(seg, "text", "")
        lines.append(f"[{idx}] {start:.1f}s-{end:.1f}s {speaker}: {text}")
    return "\n".join(lines)


class ExtractionService:
    """Runs versioned LLM extraction prompt with strict Pydantic v2 validation."""

    def __init__(self, llm: LLMProvider | None = None):
        self.llm = llm or get_llm_provider()

    async def extract(self, segments: Sequence[object]) -> ExtractionPayload:
        formatted = format_segments_for_prompt(segments)
        prompt = load_prompt("extraction_v1.md", transcript=formatted)
        return await self.llm.generate_json(prompt, ExtractionPayload, retries=2)
