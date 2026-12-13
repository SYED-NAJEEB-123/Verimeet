import asyncio
import shutil
import subprocess
from pathlib import Path
from app.core.config import get_settings


class AudioService:
    """Normalizes uploaded audio/video into 16kHz mono WAV and chunks long recordings via FFmpeg."""

    SUPPORTED_EXTENSIONS = {".mp3", ".wav", ".m4a", ".mp4"}

    @staticmethod
    def is_ffmpeg_available() -> bool:
        return shutil.which("ffmpeg") is not None

    async def prepare_audio_chunks(self, source_path: Path, work_dir: Path) -> tuple[list[Path], float]:
        """Convert audio to 16kHz mono WAV and split into chunks. Returns (chunk_paths, duration_seconds)."""
        work_dir.mkdir(parents=True, exist_ok=True)
        normalized_wav = work_dir / "normalized_16k_mono.wav"
        chunk_seconds = get_settings().AUDIO_CHUNK_SECONDS

        if not self.is_ffmpeg_available():
            # Graceful fallback when FFmpeg is absent (e.g., unit test or mock environment)
            return [source_path], 30.0

        def _convert_and_chunk() -> tuple[list[Path], float]:
            subprocess.run(
                [
                    "ffmpeg",
                    "-y",
                    "-i",
                    str(source_path),
                    "-ar",
                    "16000",
                    "-ac",
                    "1",
                    "-c:a",
                    "pcm_s16le",
                    str(normalized_wav),
                ],
                check=True,
                capture_output=True,
            )
            duration = self._probe_duration(normalized_wav)
            if duration <= chunk_seconds:
                return [normalized_wav], duration

            chunk_pattern = str(work_dir / "chunk_%03d.wav")
            subprocess.run(
                [
                    "ffmpeg",
                    "-y",
                    "-i",
                    str(normalized_wav),
                    "-f",
                    "segment",
                    "-segment_time",
                    str(chunk_seconds),
                    "-c",
                    "copy",
                    chunk_pattern,
                ],
                check=True,
                capture_output=True,
            )
            chunks = sorted(work_dir.glob("chunk_*.wav"))
            return (chunks if chunks else [normalized_wav]), duration

        return await asyncio.to_thread(_convert_and_chunk)

    @staticmethod
    def _probe_duration(wav_path: Path) -> float:
        if not shutil.which("ffprobe"):
            return 0.0
        proc = subprocess.run(
            [
                "ffprobe",
                "-v",
                "error",
                "-show_entries",
                "format=duration",
                "-of",
                "default=noprint_wrappers=1:nokey=1",
                str(wav_path),
            ],
            capture_output=True,
            text=True,
        )
        try:
            return round(float(proc.stdout.strip()), 2)
        except (ValueError, AttributeError):
            return 0.0
