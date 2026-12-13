from dataclasses import dataclass
import pytest
from app.providers.mock_llm_provider import MockLLMProvider
from app.schemas.extraction import ObjectionResolutionPayload, StanceTaggingPayload
from app.services.consensus_service import ConsensusService


@dataclass
class _Seg:
    segment_index: int
    speaker: str
    start_time: float
    end_time: float
    text: str


@pytest.mark.asyncio
async def test_stance_tagging_schema_and_resolution_ignored():
    segs = [
        _Seg(0, "Maya", 0.0, 6.0, "Let's ship the portal on Friday."),
        _Seg(1, "Liam", 6.0, 12.0, "Wait, the SSO token bug is still a blocker."),
        _Seg(2, "Maya", 12.0, 18.0, "Sounds good, Friday launch is locked."),
    ]
    svc = ConsensusService(llm=MockLLMProvider())
    res = await svc.analyze_decision("Ship portal on Friday", 0, segs, method="verimeet_full")
    assert len(res.stances) == 3
    assert any(s["stance"] == "OBJECT" and s["speaker"] == "Liam" for s in res.stances)
    assert len(res.objections) == 1
    assert res.objections[0]["resolution_status"] == "ignored"
    assert res.consensus_label == "FALSE_CONSENSUS"


@pytest.mark.asyncio
async def test_objection_resolved_leads_to_explicit_consensus():
    segs = [
        _Seg(0, "Marcus", 0.0, 6.0, "Let's freeze the budget at $45k."),
        _Seg(1, "Elena", 6.0, 12.0, "Wait, does that include staging GPUs?"),
        _Seg(2, "Marcus", 12.0, 18.0, "Yes, fixed that—staging GPUs are included."),
        _Seg(3, "Elena", 18.0, 24.0, "Fair enough, works for me now. Approved."),
        _Seg(4, "Priya", 24.0, 30.0, "Sounds good, I agree."),
    ]
    svc = ConsensusService(llm=MockLLMProvider())
    res = await svc.analyze_decision("Freeze budget at $45k", 0, segs, method="verimeet_full")
    assert len(res.objections) == 1
    assert res.objections[0]["resolution_status"] in ("answered", "conceded")
    assert res.consensus_label == "EXPLICIT"
    assert res.consensus_score >= 75.0
