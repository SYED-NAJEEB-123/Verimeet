import asyncio
from pathlib import Path
from typing import Callable
from app.core.config import get_settings
from app.providers.stt_base import STTProvider, STTTranscriptSegment


class FasterWhisperSTTProvider(STTProvider):
    """Local Speech-to-Text using faster-whisper."""

    def __init__(self):
        settings = get_settings()
        self.model_size = settings.WHISPER_MODEL_SIZE
        self.device = settings.WHISPER_DEVICE
        self.compute_type = settings.WHISPER_COMPUTE_TYPE
        self._model = None

    def _get_model(self):
        if self._model is None:
            from faster_whisper import WhisperModel
            self._model = WhisperModel(
                self.model_size,
                device=self.device,
                compute_type=self.compute_type,
            )
        return self._model

    async def transcribe(
        self,
        audio_paths: list[Path],
        chunk_offset_seconds: float = 600.0,
        progress_cb: Callable[[int, str], None] | None = None,
    ) -> list[STTTranscriptSegment]:
        def _run() -> list[STTTranscriptSegment]:
            model = self._get_model()
            all_segments: list[STTTranscriptSegment] = []
            idx = 0
            total = max(1, len(audio_paths))
            for chunk_i, wav_path in enumerate(audio_paths):
                offset = chunk_i * chunk_offset_seconds
                segments, _ = model.transcribe(str(wav_path), vad_filter=True)
                for seg in segments:
                    text = seg.text.strip()
                    if not text:
                        continue
                    all_segments.append(
                        STTTranscriptSegment(
                            segment_index=idx,
                            speaker=f"Speaker {(idx % 3) + 1}",
                            start_time=round(offset + float(seg.start), 2),
                            end_time=round(offset + float(seg.end), 2),
                            text=text,
                        )
                    )
                    idx += 1
                if progress_cb:
                    pct = 25 + int(((chunk_i + 1) / total) * 35)
                    progress_cb(pct, f"Transcribed audio chunk {chunk_i + 1}/{total}")
            return all_segments

        return await asyncio.to_thread(_run)
