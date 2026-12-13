from dataclasses import dataclass
from app.services.commitment_service import CommitmentService


@dataclass
class _Seg:
    segment_index: int
    speaker: str
    start_time: float
    end_time: float
    text: str


def test_firm_self_commitment_scores_high():
    segs = [
        _Seg(0, "Priya", 0.0, 8.0, "I'll deliver the SOC2 checklist by Friday."),
    ]
    res = CommitmentService().assess(
        task_text="Deliver the SOC2 checklist",
        owner="Priya",
        due_date="Friday",
        source_quote="I'll deliver the SOC2 checklist by Friday.",
        speaker="Priya",
        segment_index=0,
        segments=segs,
    )
    assert res.commitment_type == "FIRM"
    assert res.confidence >= 90.0
    assert res.needs_clarification is False


def test_soft_hedged_commitment_needs_clarification():
    segs = [
        _Seg(0, "Noah", 0.0, 8.0, "Maybe I can try to draft the blog post if I have time."),
    ]
    res = CommitmentService().assess(
        task_text="Draft the blog post",
        owner="Noah",
        due_date=None,
        source_quote="Maybe I can try to draft the blog post if I have time.",
        speaker="Noah",
        segment_index=0,
        segments=segs,
    )
    assert res.commitment_type == "SOFT"
    assert res.confidence < 60.0
    assert res.needs_clarification is True


def test_assigned_by_others_without_acceptance():
    segs = [
        _Seg(0, "Maya", 0.0, 8.0, "Liam, can you run the load test suite by Monday?"),
        _Seg(1, "Maya", 8.0, 14.0, "Okay, moving on to marketing."),
    ]
    res = CommitmentService().assess(
        task_text="Run the load test suite",
        owner="Liam",
        due_date="Monday",
        source_quote="Liam, can you run the load test suite by Monday?",
        speaker="Maya",
        segment_index=0,
        segments=segs,
    )
    assert res.commitment_type == "ASSIGNED-BY-OTHERS"
    assert res.needs_clarification is True
