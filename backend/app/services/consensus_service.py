from dataclasses import dataclass
import json
from typing import Sequence
from app.core.config import load_consensus_config
from app.core.prompts import load_prompt
from app.providers.factory import get_llm_provider
from app.providers.llm_base import LLMProvider
from app.schemas.extraction import (
    ObjectionResolutionPayload,
    SinglePromptConsensusPayload,
    StanceTaggingPayload,
)
from app.services.extraction_service import format_segments_for_prompt


@dataclass
class ConsensusAnalysisResult:
    method: str
    consensus_label: str  # EXPLICIT | IMPLICIT | CONTESTED | FALSE_CONSENSUS
    consensus_score: float
    breakdown: dict
    stances: list[dict]
    objections: list[dict]


class ConsensusService:
    """Feature F: Consensus Integrity Analysis (rule-based, single-prompt LLM, and full VeriMeet)."""

    def __init__(self, llm: LLMProvider | None = None):
        self.llm = llm or get_llm_provider()

    async def analyze_decision(
        self,
        decision_statement: str,
        decision_segment_index: int,
        segments: Sequence[object],
        method: str = "verimeet_full",
        disable_components: list[str] | None = None,
    ) -> ConsensusAnalysisResult:
        cfg = load_consensus_config()
        radius = int(cfg.get("window_radius_segments", 4))
        window = [
            seg
            for seg in segments
            if abs(int(getattr(seg, "segment_index", 0)) - decision_segment_index) <= radius
        ]
        if not window:
            window = list(segments)

        if method == "rule_based":
            return self._run_rule_based(decision_statement, window, cfg, disable_components)
        if method == "single_prompt_llm":
            return await self._run_single_prompt(decision_statement, window)
        return await self._run_verimeet_full(
            decision_statement, window, segments, cfg, disable_components
        )

    async def _run_verimeet_full(
        self,
        decision_statement: str,
        window: Sequence[object],
        all_segments: Sequence[object],
        cfg: dict,
        disable_components: list[str] | None = None,
    ) -> ConsensusAnalysisResult:
        formatted_window = format_segments_for_prompt(window)
        stance_prompt = load_prompt(
            "stance_tagging_v1.md",
            decision_statement=decision_statement,
            window_segments=formatted_window,
        )
        stance_payload = await self.llm.generate_json(stance_prompt, StanceTaggingPayload, retries=2)

        seg_map = {int(getattr(s, "segment_index", 0)): s for s in window}
        stances: list[dict] = []
        raw_objections: list[dict] = []

        for item in stance_payload.stances:
            seg = seg_map.get(item.segment_index)
            quote = getattr(seg, "text", "") if seg else ""
            ts = float(getattr(seg, "start_time", 0.0)) if seg else 0.0
            entry = {
                "segment_index": item.segment_index,
                "speaker": item.speaker,
                "timestamp_start": ts,
                "quote": quote,
                "stance": item.stance,
                "hedging_score": item.hedging_score,
                "rationale": item.rationale,
            }
            stances.append(entry)
            if item.stance == "OBJECT":
                raw_objections.append(entry)

        objections: list[dict] = []
        if raw_objections:
            max_obj_idx = min(o["segment_index"] for o in raw_objections)
            following = [s for s in window if int(getattr(s, "segment_index", 0)) > max_obj_idx]
            res_prompt = load_prompt(
                "objection_resolution_v1.md",
                decision_statement=decision_statement,
                objections_json=json.dumps(
                    [
                        {
                            "segment_index": o["segment_index"],
                            "speaker": o["speaker"],
                            "quote": o["quote"],
                        }
                        for o in raw_objections
                    ]
                ),
                following_segments=format_segments_for_prompt(following),
            )
            res_payload = await self.llm.generate_json(
                res_prompt, ObjectionResolutionPayload, retries=2
            )
            res_map = {r.objection_segment_index: r for r in res_payload.resolutions}
            for obj in raw_objections:
                res = res_map.get(obj["segment_index"])
                objections.append(
                    {
                        "segment_index": obj["segment_index"],
                        "speaker": obj["speaker"],
                        "timestamp_start": obj["timestamp_start"],
                        "quote": obj["quote"],
                        "resolution_status": res.resolution_status if res else "ignored",
                        "resolved_by_segment_index": res.resolved_by_segment_index if res else None,
                        "explanation": res.explanation if res else "Unaddressed objection.",
                    }
                )

        all_speakers = {getattr(s, "speaker", "Speaker") for s in all_segments} or {"Speaker"}
        return self._score_and_classify(
            method="verimeet_full",
            stances=stances,
            objections=objections,
            total_speakers=len(all_speakers),
            cfg=cfg,
            disable_components=disable_components or [],
        )

    def _run_rule_based(
        self,
        decision_statement: str,
        window: Sequence[object],
        cfg: dict,
        disable_components: list[str] | None = None,
    ) -> ConsensusAnalysisResult:
        stances: list[dict] = []
        objections: list[dict] = []
        for seg in window:
            text = getattr(seg, "text", "")
            low = text.lower()
            idx = int(getattr(seg, "segment_index", 0))
            speaker = getattr(seg, "speaker", "Speaker")
            ts = float(getattr(seg, "start_time", 0.0))
            hedges = sum(1 for h in ("maybe", "guess", "probably", "not sure", "might") if h in low)
            hedging_score = min(1.0, hedges * 0.35)

            if any(w in low for w in ("wait", "hold on", "concern", "disagree", "blocker", "not ready", "risk", "can't", "cannot", "broken")):
                stance = "OBJECT"
                objections.append(
                    {
                        "segment_index": idx,
                        "speaker": speaker,
                        "timestamp_start": ts,
                        "quote": text,
                        "resolution_status": "ignored",
                        "resolved_by_segment_index": None,
                        "explanation": "Rule-based baseline marks objections unresolved unless explicit concession keyword follows.",
                    }
                )
            elif any(w in low for w in ("agree", "sounds good", "approved", "yes", "works for me", "+1", "confirmed")):
                stance = "AGREE"
            elif any(w in low for w in ("defer", "postpone", "table this", "next week")):
                stance = "DEFER"
            elif "?" in text:
                stance = "QUESTION"
            elif any(w in low for w in ("let's", "propose", "we should")):
                stance = "PROPOSE"
            else:
                stance = "NEUTRAL"

            stances.append(
                {
                    "segment_index": idx,
                    "speaker": speaker,
                    "timestamp_start": ts,
                    "quote": text,
                    "stance": stance,
                    "hedging_score": hedging_score,
                    "rationale": "Rule-based lexical match",
                }
            )

        # Simple rule-based resolution check
        for obj in objections:
            for seg in window:
                s_idx = int(getattr(seg, "segment_index", 0))
                s_low = getattr(seg, "text", "").lower()
                if s_idx > obj["segment_index"] and any(k in s_low for k in ("fixed", "resolved", "fair enough", "mitigation")):
                    obj["resolution_status"] = "answered"
                    obj["resolved_by_segment_index"] = s_idx
                    obj["explanation"] = "Matched resolution keyword in later segment."
                    break

        total_speakers = len({getattr(s, "speaker", "Speaker") for s in window} or {"Speaker"})
        return self._score_and_classify(
            method="rule_based",
            stances=stances,
            objections=objections,
            total_speakers=total_speakers,
            cfg=cfg,
            disable_components=disable_components or [],
        )

    async def _run_single_prompt(
        self, decision_statement: str, window: Sequence[object]
    ) -> ConsensusAnalysisResult:
        prompt = load_prompt(
            "single_prompt_consensus_v1.md",
            decision_statement=decision_statement,
            window_segments=format_segments_for_prompt(window),
        )
        res = await self.llm.generate_json(prompt, SinglePromptConsensusPayload, retries=2)
        return ConsensusAnalysisResult(
            method="single_prompt_llm",
            consensus_label=res.consensus_label,
            consensus_score=round(res.consensus_score, 1),
            breakdown={"rationale": res.rationale, "ablation_disabled": []},
            stances=[],
            objections=[],
        )

    def _score_and_classify(
        self,
        method: str,
        stances: list[dict],
        objections: list[dict],
        total_speakers: int,
        cfg: dict,
        disable_components: list[str],
    ) -> ConsensusAnalysisResult:
        weights = dict(cfg.get("score_weights", {}))
        thresholds = cfg.get("thresholds", {})

        # Apply ablation switches by zeroing disabled weights and re-normalizing
        active_weights = {
            k: (0.0 if k in disable_components else float(v))
            for k, v in weights.items()
        }
        weight_sum = sum(active_weights.values()) or 1.0

        agreeing_speakers = {s["speaker"] for s in stances if s["stance"] == "AGREE"}
        proposing_speakers = {s["speaker"] for s in stances if s["stance"] == "PROPOSE"}
        active_speakers = {s["speaker"] for s in stances if s["stance"] != "NEUTRAL"}
        window_speakers = {s["speaker"] for s in stances} or {"Speaker"}

        # 1. Distinct agreeing speakers score
        if "distinct_agreeing_speakers" in disable_components:
            agree_component = 0.5
        else:
            target_agree = max(2, min(len(window_speakers), 3))
            agree_component = min(1.0, len(agreeing_speakers) / target_agree)

        # 2. Objection resolution ratio
        total_obj = len(objections)
        resolved_obj = sum(1 for o in objections if o["resolution_status"] in ("answered", "conceded"))
        unresolved_obj = total_obj - resolved_obj
        if "objection_resolution_ratio" in disable_components:
            obj_component = 1.0
        elif total_obj == 0:
            obj_component = 1.0
        else:
            obj_component = resolved_obj / total_obj

        # 3. Speaker participation coverage
        if "speaker_participation_coverage" in disable_components:
            participation_component = 0.5
        else:
            denom_speakers = max(1, min(total_speakers, len(window_speakers) + 1))
            participation_component = min(1.0, len(active_speakers) / denom_speakers)

        # 4. Low hedging bonus
        hedges = [float(s.get("hedging_score", 0.0)) for s in stances if s["stance"] in ("PROPOSE", "AGREE")]
        avg_hedging = sum(hedges) / len(hedges) if hedges else 0.1
        if "low_hedging_bonus" in disable_components:
            hedging_component = 0.5
        else:
            hedging_component = max(0.0, 1.0 - avg_hedging)

        raw_score = (
            active_weights.get("distinct_agreeing_speakers", 0.0) * agree_component
            + active_weights.get("objection_resolution_ratio", 0.0) * obj_component
            + active_weights.get("speaker_participation_coverage", 0.0) * participation_component
            + active_weights.get("low_hedging_bonus", 0.0) * hedging_component
        ) / weight_sum

        score = round(max(0.0, min(100.0, raw_score * 100.0)), 1)

        explicit_min = float(thresholds.get("explicit_min_score", 75.0))
        implicit_min = float(thresholds.get("implicit_min_score", 52.0))
        min_agree_explicit = int(thresholds.get("min_distinct_agreeing_for_explicit", 2))
        defer_count = sum(1 for s in stances if s["stance"] == "DEFER")

        use_obj_rule = "objection_resolution_ratio" not in disable_components
        use_agree_gate = "distinct_agreeing_speakers" not in disable_components

        # Classification rules grounded in objection resolution and speaker agreement
        if use_obj_rule and unresolved_obj > 0 and len(agreeing_speakers) >= 1 and defer_count == 0:
            label = "FALSE_CONSENSUS"
            score = min(score, 46.0)
        elif use_obj_rule and (unresolved_obj > 0 or (defer_count >= 1 and len(agreeing_speakers) < min_agree_explicit)):
            label = "CONTESTED"
            score = min(score, 49.0)
        elif score >= explicit_min and (not use_agree_gate or len(agreeing_speakers) >= min_agree_explicit):
            label = "EXPLICIT"
        elif (
            "low_hedging_bonus" not in disable_components
            and avg_hedging >= 0.30
        ):
            label = "IMPLICIT"
        elif score >= implicit_min:
            label = "IMPLICIT"
        else:
            label = "CONTESTED" if total_obj > 0 else "IMPLICIT"

        breakdown = {
            "distinct_agreeing_speakers": len(agreeing_speakers),
            "total_speakers_in_window": len(window_speakers),
            "resolved_objections": resolved_obj,
            "unresolved_objections": unresolved_obj,
            "participation_coverage": round(participation_component, 2),
            "avg_hedging": round(avg_hedging, 2),
            "component_scores": {
                "distinct_agreeing_speakers": round(agree_component * 100, 1),
                "objection_resolution_ratio": round(obj_component * 100, 1),
                "speaker_participation_coverage": round(participation_component * 100, 1),
                "low_hedging_bonus": round(hedging_component * 100, 1),
            },
            "ablation_disabled": list(disable_components),
        }

        return ConsensusAnalysisResult(
            method=method,
            consensus_label=label,
            consensus_score=score,
            breakdown=breakdown,
            stances=stances,
            objections=objections,
        )
