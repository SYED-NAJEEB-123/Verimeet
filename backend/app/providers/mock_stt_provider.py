from pathlib import Path
from typing import Callable
from app.providers.stt_base import STTProvider, STTTranscriptSegment


class MockSTTProvider(STTProvider):
    """Deterministic fallback STT provider for offline environments and tests."""

    async def transcribe(
        self,
        audio_paths: list[Path],
        chunk_offset_seconds: float = 600.0,
        progress_cb: Callable[[int, str], None] | None = None,
    ) -> list[STTTranscriptSegment]:
        if progress_cb:
            progress_cb(55, "Completed mock audio transcription")
        return [
            STTTranscriptSegment(0, "Maya", 0.0, 7.5, "Let's finalize the customer portal rollout for Friday."),
            STTTranscriptSegment(1, "Liam", 7.5, 15.0, "Wait, the SSO token refresh bug in staging is still a blocker."),
            STTTranscriptSegment(2, "Maya", 15.0, 22.0, "Sounds good, let's lock Friday launch and move on to marketing."),
            STTTranscriptSegment(3, "Priya", 22.0, 30.0, "I'll update the release checklist by Thursday afternoon."),
        ]
