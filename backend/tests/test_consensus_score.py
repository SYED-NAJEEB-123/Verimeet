from dataclasses import dataclass
import pytest
from app.providers.mock_llm_provider import MockLLMProvider
from app.services.consensus_service import ConsensusService


@dataclass
class _Seg:
    segment_index: int
    speaker: str
    start_time: float
    end_time: float
    text: str


@pytest.mark.asyncio
async def test_consensus_methods_and_ablation_switches():
    segs = [
        _Seg(0, "Maya", 0.0, 6.0, "Let's launch on Friday."),
        _Seg(1, "Liam", 6.0, 12.0, "Hold on, load testing has not passed yet—huge risk."),
        _Seg(2, "Noah", 12.0, 18.0, "Sounds good, let's lock Friday."),
    ]
    svc = ConsensusService(llm=MockLLMProvider())
    full = await svc.analyze_decision("Launch on Friday", 0, segs, method="verimeet_full")
    rule = await svc.analyze_decision("Launch on Friday", 0, segs, method="rule_based")
    single = await svc.analyze_decision("Launch on Friday", 0, segs, method="single_prompt_llm")
    ablated = await svc.analyze_decision(
        "Launch on Friday",
        0,
        segs,
        method="verimeet_full",
        disable_components=["objection_resolution_ratio"],
    )

    assert full.consensus_label == "FALSE_CONSENSUS"
    assert rule.consensus_label == "FALSE_CONSENSUS"
    assert single.consensus_label == "FALSE_CONSENSUS"
    assert ablated.consensus_score > full.consensus_score
    assert "objection_resolution_ratio" in ablated.breakdown["ablation_disabled"]
