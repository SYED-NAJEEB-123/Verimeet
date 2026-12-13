from dataclasses import dataclass
from pathlib import Path
import re


@dataclass
class ParsedSegment:
    segment_index: int
    speaker: str
    start_time: float
    end_time: float
    text: str


_TS_LINE_RE = re.compile(
    r"^(?:\[(?P<ts1>\d{1,2}:)?(?P<ts2>\d{1,2}:\d{2}(?:\.\d+)?)\]\s*)?(?P<speaker>[A-Za-z][A-Za-z0-9 _.-]{0,40}):\s*(?P<text>.+)$"
)
_VTT_CUE_RE = re.compile(
    r"(?P<start>(?:\d{2}:)?\d{2}:\d{2}[.,]\d{3})\s*-->\s*(?P<end>(?:\d{2}:)?\d{2}:\d{2}[.,]\d{3})"
)


def _hms_to_seconds(ts: str) -> float:
    ts = ts.replace(",", ".").strip()
    parts = ts.split(":")
    if len(parts) == 3:
        return round(int(parts[0]) * 3600 + int(parts[1]) * 60 + float(parts[2]), 2)
    if len(parts) == 2:
        return round(int(parts[0]) * 60 + float(parts[1]), 2)
    return 0.0


class TranscriptParserService:
    """Parses txt, vtt, srt, and docx meeting transcripts into timestamped speaker segments."""

    SUPPORTED_EXTENSIONS = {".txt", ".vtt", ".srt", ".docx"}

    def parse_file(self, path: Path) -> list[ParsedSegment]:
        ext = path.suffix.lower()
        if ext == ".docx":
            from docx import Document

            doc = Document(str(path))
            raw = "\n".join(p.text for p in doc.paragraphs if p.text.strip())
            return self.parse_text(raw, fmt="txt")
        raw = path.read_text(encoding="utf-8", errors="replace")
        fmt = ext.lstrip(".")
        return self.parse_text(raw, fmt=fmt)

    def parse_text(self, raw_text: str, fmt: str = "txt") -> list[ParsedSegment]:
        fmt = fmt.lower()
        if fmt in ("vtt", "srt"):
            segs = self._parse_vtt_or_srt(raw_text)
            if segs:
                return segs
        return self._parse_plain_lines(raw_text)

    def _parse_vtt_or_srt(self, raw_text: str) -> list[ParsedSegment]:
        segments: list[ParsedSegment] = []
        lines = raw_text.splitlines()
        i = 0
        idx = 0
        while i < len(lines):
            line = lines[i].strip()
            cue_match = _VTT_CUE_RE.search(line)
            if cue_match:
                start = _hms_to_seconds(cue_match.group("start"))
                end = _hms_to_seconds(cue_match.group("end"))
                i += 1
                utterance_lines = []
                while i < len(lines) and lines[i].strip():
                    utterance_lines.append(lines[i].strip())
                    i += 1
                joined = " ".join(utterance_lines).strip()
                if joined:
                    speaker, text = self._split_speaker(joined, fallback=f"Speaker {(idx % 3) + 1}")
                    segments.append(ParsedSegment(idx, speaker, start, max(end, start + 1.0), text))
                    idx += 1
            i += 1
        return segments

    def _parse_plain_lines(self, raw_text: str) -> list[ParsedSegment]:
        segments: list[ParsedSegment] = []
        cursor = 0.0
        idx = 0
        for raw_line in raw_text.splitlines():
            line = raw_line.strip()
            if not line or line.upper() == "WEBVTT":
                continue
            m = _TS_LINE_RE.match(line)
            if m:
                ts_prefix = (m.group("ts1") or "") + (m.group("ts2") or "")
                start = _hms_to_seconds(ts_prefix) if ts_prefix else cursor
                speaker = m.group("speaker").strip()
                text = m.group("text").strip()
            else:
                start = cursor
                speaker = f"Speaker {(idx % 2) + 1}"
                text = line
            duration = max(4.0, round(len(text.split()) * 0.45, 2))
            end = round(start + duration, 2)
            segments.append(ParsedSegment(idx, speaker, start, end, text))
            cursor = end
            idx += 1
        return segments

    @staticmethod
    def _split_speaker(line: str, fallback: str) -> tuple[str, str]:
        v_match = re.match(r"^<v\s+([^>]+)>(.+)$", line)
        if v_match:
            return v_match.group(1).strip(), v_match.group(2).strip()
        colon_match = re.match(r"^([A-Za-z][A-Za-z0-9 _.-]{0,35}):\s*(.+)$", line)
        if colon_match:
            return colon_match.group(1).strip(), colon_match.group(2).strip()
        return fallback, line

    @staticmethod
    def compute_talk_time_share(segments: list[ParsedSegment]) -> dict[str, float]:
        totals: dict[str, float] = {}
        for seg in segments:
            dur = max(1.0, seg.end_time - seg.start_time)
            totals[seg.speaker] = totals.get(seg.speaker, 0.0) + dur
        grand = sum(totals.values()) or 1.0
        return {spk: round((val / grand) * 100.0, 1) for spk, val in sorted(totals.items())}
