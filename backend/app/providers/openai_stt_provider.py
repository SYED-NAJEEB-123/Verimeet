from pathlib import Path
from typing import Callable
from app.core.config import get_settings
from app.providers.stt_base import STTProvider, STTTranscriptSegment


class OpenAISTTProvider(STTProvider):
    """Cloud Speech-to-Text using OpenAI Whisper API."""

    def __init__(self):
        settings = get_settings()
        if not settings.OPENAI_API_KEY:
            raise ValueError("OPENAI_API_KEY is required for OpenAISTTProvider")
        self.api_key = settings.OPENAI_API_KEY
        self.model = settings.OPENAI_STT_MODEL

    async def transcribe(
        self,
        audio_paths: list[Path],
        chunk_offset_seconds: float = 600.0,
        progress_cb: Callable[[int, str], None] | None = None,
    ) -> list[STTTranscriptSegment]:
        from openai import AsyncOpenAI

        client = AsyncOpenAI(api_key=self.api_key)
        all_segments: list[STTTranscriptSegment] = []
        idx = 0
        total = max(1, len(audio_paths))

        for chunk_i, wav_path in enumerate(audio_paths):
            offset = chunk_i * chunk_offset_seconds
            with wav_path.open("rb") as audio_file:
                resp = await client.audio.transcriptions.create(
                    model=self.model,
                    file=audio_file,
                    response_format="verbose_json",
                )
            segments = getattr(resp, "segments", None) or []
            if segments:
                for seg in segments:
                    text = getattr(seg, "text", "") or (seg.get("text", "") if isinstance(seg, dict) else "")
                    start = getattr(seg, "start", 0.0) if not isinstance(seg, dict) else seg.get("start", 0.0)
                    end = getattr(seg, "end", 0.0) if not isinstance(seg, dict) else seg.get("end", 0.0)
                    if str(text).strip():
                        all_segments.append(
                            STTTranscriptSegment(
                                segment_index=idx,
                                speaker=f"Speaker {(idx % 3) + 1}",
                                start_time=round(offset + float(start), 2),
                                end_time=round(offset + float(end), 2),
                                text=str(text).strip(),
                            )
                        )
                        idx += 1
            elif getattr(resp, "text", None):
                all_segments.append(
                    STTTranscriptSegment(
                        segment_index=idx,
                        speaker="Speaker 1",
                        start_time=round(offset, 2),
                        end_time=round(offset + 15.0, 2),
                        text=resp.text.strip(),
                    )
                )
                idx += 1

            if progress_cb:
                pct = 25 + int(((chunk_i + 1) / total) * 35)
                progress_cb(pct, f"Transcribed audio chunk {chunk_i + 1}/{total}")

        return all_segments
