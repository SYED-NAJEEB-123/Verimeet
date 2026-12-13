from abc import ABC, abstractmethod
from dataclasses import dataclass
from pathlib import Path
from typing import Callable


@dataclass
class STTTranscriptSegment:
    segment_index: int
    speaker: str
    start_time: float
    end_time: float
    text: str


class STTProvider(ABC):
    """Abstract interface for Speech-to-Text providers."""

    @abstractmethod
    async def transcribe(
        self,
        audio_paths: list[Path],
        chunk_offset_seconds: float = 0.0,
        progress_cb: Callable[[int, str], None] | None = None,
    ) -> list[STTTranscriptSegment]:
        """Transcribe normalized 16kHz mono WAV chunks into timestamped segments."""
