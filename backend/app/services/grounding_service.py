from dataclasses import dataclass
from difflib import SequenceMatcher
import re
from typing import Sequence


@dataclass
class GroundingResult:
    grounding_score: float
    possible_hallucination: bool
    matched_segment_index: int
    timestamp_start: float
    timestamp_end: float
    evidence_span: dict


def _normalize(text: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"[^\w\s]", "", text.lower())).strip()


class GroundingService:
    """Feature A: Evidence-Grounded Extraction ('Click-to-Proof') verifier."""

    HALLUCINATION_THRESHOLD = 65.0

    def verify_quote(
        self,
        quote: str,
        segments: Sequence[object],
        hint_segment_index: int | None = None,
    ) -> GroundingResult:
        if not segments:
            return GroundingResult(
                grounding_score=0.0,
                possible_hallucination=True,
                matched_segment_index=0,
                timestamp_start=0.0,
                timestamp_end=0.0,
                evidence_span={"char_start": 0, "char_end": 0, "matched_text": ""},
            )

        norm_quote = _normalize(quote)
        if not norm_quote:
            first = segments[0]
            return GroundingResult(
                grounding_score=0.0,
                possible_hallucination=True,
                matched_segment_index=getattr(first, "segment_index", 0),
                timestamp_start=float(getattr(first, "start_time", 0.0)),
                timestamp_end=float(getattr(first, "end_time", 0.0)),
                evidence_span={"char_start": 0, "char_end": 0, "matched_text": ""},
            )

        quote_tokens = set(norm_quote.split())
        best_score = -1.0
        best_seg = segments[0]
        best_span = {"char_start": 0, "char_end": 0, "matched_text": ""}

        for seg in segments:
            seg_text = getattr(seg, "text", "")
            seg_idx = getattr(seg, "segment_index", 0)
            norm_seg = _normalize(seg_text)
            if not norm_seg:
                continue

            # 1. Exact substring match (highest confidence)
            if norm_quote in norm_seg:
                score = 100.0
                pos = seg_text.lower().find(quote.lower().strip())
                char_start = max(0, pos)
                char_end = char_start + len(quote) if pos >= 0 else len(seg_text)
                best_score = score
                best_seg = seg
                best_span = {
                    "char_start": char_start,
                    "char_end": min(len(seg_text), char_end),
                    "matched_text": seg_text,
                    "match_type": "exact",
                }
                break

            # 2. Fuzzy similarity + token overlap
            seq_ratio = SequenceMatcher(None, norm_quote, norm_seg).ratio() * 100.0
            seg_tokens = set(norm_seg.split())
            overlap = (
                (len(quote_tokens & seg_tokens) / max(1, len(quote_tokens))) * 100.0
            )
            combined = 0.55 * overlap + 0.45 * seq_ratio
            if hint_segment_index is not None and seg_idx == hint_segment_index:
                combined = min(100.0, combined + 4.0)

            if combined > best_score:
                best_score = combined
                best_seg = seg
                best_span = {
                    "char_start": 0,
                    "char_end": len(seg_text),
                    "matched_text": seg_text,
                    "match_type": "fuzzy",
                }

        final_score = round(max(0.0, min(100.0, best_score)), 1)
        return GroundingResult(
            grounding_score=final_score,
            possible_hallucination=final_score < self.HALLUCINATION_THRESHOLD,
            matched_segment_index=int(getattr(best_seg, "segment_index", 0)),
            timestamp_start=float(getattr(best_seg, "start_time", 0.0)),
            timestamp_end=float(getattr(best_seg, "end_time", 0.0)),
            evidence_span=best_span,
        )
