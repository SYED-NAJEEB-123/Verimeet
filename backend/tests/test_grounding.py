from dataclasses import dataclass
from app.services.grounding_service import GroundingService


@dataclass
class _Seg:
    segment_index: int
    speaker: str
    start_time: float
    end_time: float
    text: str


def test_exact_quote_grounding_scores_100():
    segs = [
        _Seg(0, "Maya", 0.0, 8.0, "Let's freeze the Q3 budget at $45k."),
        _Seg(1, "Liam", 8.0, 15.0, "Agreed, works for me."),
    ]
    res = GroundingService().verify_quote("Let's freeze the Q3 budget at $45k.", segs, 0)
    assert res.grounding_score == 100.0
    assert res.possible_hallucination is False
    assert res.matched_segment_index == 0
    assert res.timestamp_start == 0.0


def test_fabricated_quote_flagged_as_possible_hallucination():
    segs = [
        _Seg(0, "Maya", 0.0, 8.0, "Let's review the onboarding funnel metrics tomorrow."),
        _Seg(1, "Liam", 8.0, 15.0, "Sounds good, let's check retention cohorts."),
    ]
    res = GroundingService().verify_quote(
        "Everyone approved doubling the enterprise price to $999 per seat.", segs, 1
    )
    assert res.grounding_score < 65.0
    assert res.possible_hallucination is True
