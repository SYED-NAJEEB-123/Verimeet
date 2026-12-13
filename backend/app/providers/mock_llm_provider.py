import json
import re
from typing import TypeVar
from pydantic import BaseModel
from app.providers.llm_base import LLMProvider
from app.schemas.commitment_tracker import (
    CommitmentClarityLLMResult,
    CommitmentExtractionPayload,
    FollowupVerifyLLMResult,
)
from app.schemas.minutes import MinutesLLMPayload
from app.schemas.extraction import (
    DriftExplanationPayload,
    ExtractionPayload,
    ObjectionResolutionPayload,
    SinglePromptConsensusPayload,
    StanceTaggingPayload,
)

T = TypeVar("T", bound=BaseModel)

_SEGMENT_LINE_RE = re.compile(
    r"^\[(?P<idx>\d+)\]\s*(?P<start>\d+(?:\.\d+)?)s(?:-(?P<end>\d+(?:\.\d+)?)s)?\s*(?P<speaker>[^:]+):\s*(?P<text>.+)$"
)


def _parse_prompt_segments(prompt: str) -> list[dict]:
    segments = []
    for line in prompt.splitlines():
        m = _SEGMENT_LINE_RE.match(line.strip())
        if m:
            start = float(m.group("start"))
            end = float(m.group("end") or (start + 8.0))
            segments.append(
                {
                    "segment_index": int(m.group("idx")),
                    "start_time": start,
                    "end_time": end,
                    "speaker": m.group("speaker").strip(),
                    "text": m.group("text").strip(),
                }
            )
    return segments


class MockLLMProvider(LLMProvider):
    """Deterministic transcript-grounded analyzer used when no API key is configured or in tests."""

    async def generate_json(
        self, prompt: str, schema: type[T], retries: int = 2
    ) -> T:
        if schema is ExtractionPayload:
            return schema.model_validate(self._extract_meeting(prompt))
        if schema is StanceTaggingPayload:
            return schema.model_validate(self._tag_stances(prompt))
        if schema is ObjectionResolutionPayload:
            return schema.model_validate(self._resolve_objections(prompt))
        if schema is SinglePromptConsensusPayload:
            return schema.model_validate(self._single_prompt_consensus(prompt))
        if schema is DriftExplanationPayload:
            return schema.model_validate(self._drift_explanation(prompt))
        if schema is CommitmentExtractionPayload:
            return schema.model_validate(self._extract_commitments(prompt))
        if schema is CommitmentClarityLLMResult:
            return schema.model_validate(self._score_commitment_clarity(prompt))
        if schema is FollowupVerifyLLMResult:
            return schema.model_validate(self._verify_followup(prompt))
        if schema is MinutesLLMPayload:
            return schema.model_validate(self._generate_minutes(prompt))
        raise ValueError(f"MockLLMProvider does not support schema {schema.__name__}")

    def _extract_meeting(self, prompt: str) -> dict:
        segments = _parse_prompt_segments(prompt)
        if not segments:
            return {
                "summary": "Meeting transcript processed with no structured utterances.",
                "key_topics": ["General Discussion"],
                "decisions": [],
                "action_items": [],
            }

        decisions = []
        action_items = []
        topics: list[str] = []

        is_decision_re = re.compile(
            r"\b(let's|agreed|we'll go with|decision|decided|ship|launch|approve|approved|confirm|confirmed|freeze|adopt|switch|cancel|delay|move to)\b"
        )
        is_action_re = re.compile(
            r"\b(i'll|i will|i can|can you|please|need to|action item|follow up|will send|will prepare|will update|will publish|will fix|will audit|will deploy|will review|will schedule|will draft|will share)\b"
        )

        for seg in segments:
            low = seg["text"].lower()
            # Topic heuristic
            for kw, label in [
                ("launch", "Launch Timeline"),
                ("release", "Release Readiness"),
                ("budget", "Budget Allocation"),
                ("security", "Security & Audit"),
                ("sso", "SSO Migration"),
                ("api", "API Architecture"),
                ("onboard", "Customer Onboarding"),
                ("documentation", "Documentation"),
                ("qa", "QA & Testing"),
                ("prompt", "Prompt Engineering"),
                ("validation", "Schema Validation"),
            ]:
                if kw in low and label not in topics:
                    topics.append(label)

            if is_decision_re.search(low) and not low.strip().endswith("?"):
                if len(decisions) < 4:
                    topic = self._infer_topic(low)
                    decisions.append(
                        {
                            "topic": topic,
                            "statement": seg["text"],
                            "source_quote": seg["text"],
                            "speaker": seg["speaker"],
                            "segment_index": seg["segment_index"],
                            "timestamp_start": seg["start_time"],
                            "timestamp_end": seg["end_time"],
                        }
                    )

            if is_action_re.search(low):
                owner = self._infer_owner(seg["text"], seg["speaker"])
                due = self._infer_due_date(seg["text"])
                action_items.append(
                    {
                        "task": self._clean_task_text(seg["text"]),
                        "owner": owner,
                        "due_date": due,
                        "source_quote": seg["text"],
                        "speaker": seg["speaker"],
                        "segment_index": seg["segment_index"],
                        "timestamp_start": seg["start_time"],
                        "timestamp_end": seg["end_time"],
                    }
                )

        if not decisions and segments:
            mid = segments[len(segments) // 2]
            decisions.append(
                {
                    "topic": "Meeting Outcome",
                    "statement": mid["text"],
                    "source_quote": mid["text"],
                    "speaker": mid["speaker"],
                    "segment_index": mid["segment_index"],
                    "timestamp_start": mid["start_time"],
                    "timestamp_end": mid["end_time"],
                }
            )

        if not topics:
            topics = ["Team Sync", "Execution Plan"]

        speakers = sorted({s["speaker"] for s in segments})
        summary = (
            f"Discussion among {', '.join(speakers[:4])} covering {', '.join(topics[:3])}. "
            f"Captured {len(decisions)} key decision(s) and {len(action_items)} action item(s)."
        )
        return {
            "summary": summary,
            "key_topics": topics[:6],
            "decisions": decisions,
            "action_items": action_items[:8],
        }

    def _tag_stances(self, prompt: str) -> dict:
        segments = _parse_prompt_segments(prompt)
        stances = []
        for seg in segments:
            low = seg["text"].lower()
            hedges = sum(
                1 for h in ("maybe", "i guess", "probably", "sort of", "not sure", "might", "try to")
                if h in low
            )
            hedging_score = min(1.0, hedges * 0.35)

            if any(w in low for w in ("wait", "hold on", "object", "disagree", "concern", "blocker", "not ready", "risk", "cannot", "can't", "broken", "won't work", "push back")):
                stance = "OBJECT"
                rationale = "Raises a concern, blocker, or disagreement."
            elif any(w in low for w in ("postpone", "defer", "next week", "revisit later", "table this", "push to next")):
                stance = "DEFER"
                rationale = "Suggests deferring the decision."
            elif "?" in seg["text"] or low.startswith(("what ", "why ", "how ", "when ", "are we ", "do we ")):
                stance = "QUESTION"
                rationale = "Asks an open question about the proposal."
            elif any(w in low for w in ("agree", "sounds good", "approved", "let's do it", "+1", "works for me", "confirmed", "ship it", "yes,", "i'm in", "count me in")):
                stance = "AGREE"
                rationale = "Explicitly signals agreement or approval."
            elif any(w in low for w in ("propose", "suggest", "let's ", "we should", "plan is", "recommend")):
                stance = "PROPOSE"
                rationale = "Introduces or frames the proposal."
            else:
                stance = "NEUTRAL"
                rationale = "Contextual or procedural statement."

            stances.append(
                {
                    "segment_index": seg["segment_index"],
                    "speaker": seg["speaker"],
                    "stance": stance,
                    "hedging_score": round(hedging_score, 2),
                    "rationale": rationale,
                }
            )
        return {"stances": stances}

    def _resolve_objections(self, prompt: str) -> dict:
        # Extract objections JSON block if present
        obj_match = re.search(r"Objections raised:\s*(\[.*?\])\s*Subsequent", prompt, re.DOTALL)
        objections = json.loads(obj_match.group(1)) if obj_match else []
        following = _parse_prompt_segments(prompt.split("Subsequent discussion segments")[-1])

        resolutions = []
        for obj in objections:
            obj_idx = obj["segment_index"]
            obj_speaker = obj.get("speaker", "")
            later = [s for s in following if s["segment_index"] > obj_idx]
            status = "ignored"
            resolved_by = None
            explanation = "No subsequent speaker directly addressed or resolved this objection."

            for seg in later:
                low = seg["text"].lower()
                if seg["speaker"] == obj_speaker and any(
                    w in low for w in ("okay", "fair enough", "fine", "works for me", "i concede", "alright", "sounds good now")
                ):
                    status = "conceded"
                    resolved_by = seg["segment_index"]
                    explanation = f"{obj_speaker} conceded after follow-up discussion."
                    break
                if any(
                    w in low for w in ("fixed", "resolved", "we'll add", "mitigation", "addressed", "patch", "we can scope", "good catch", "adjusted")
                ):
                    status = "answered"
                    resolved_by = seg["segment_index"]
                    explanation = f"Addressed by {seg['speaker']}: {seg['text'][:80]}"
                    break

            resolutions.append(
                {
                    "objection_segment_index": obj_idx,
                    "resolution_status": status,
                    "resolved_by_segment_index": resolved_by,
                    "explanation": explanation,
                }
            )
        return {"resolutions": resolutions}

    def _single_prompt_consensus(self, prompt: str) -> dict:
        segments = _parse_prompt_segments(prompt)
        agrees = sum(1 for s in segments if any(w in s["text"].lower() for w in ("agree", "sounds good", "yes", "approved")))
        objects = sum(1 for s in segments if any(w in s["text"].lower() for w in ("wait", "concern", "not ready", "disagree", "risk", "blocker")))
        if objects >= 1 and agrees >= 1:
            return {"consensus_label": "FALSE_CONSENSUS", "consensus_score": 38.0, "rationale": "Apparent agreement despite unresolved objections."}
        if objects >= 1:
            return {"consensus_label": "CONTESTED", "consensus_score": 32.0, "rationale": "Active disagreement without sign-off."}
        if agrees >= 2:
            return {"consensus_label": "EXPLICIT", "consensus_score": 84.0, "rationale": "Multiple speakers agreed."}
        return {"consensus_label": "IMPLICIT", "consensus_score": 60.0, "rationale": "No objections raised, limited explicit sign-off."}

    def _drift_explanation(self, prompt: str) -> dict:
        flag_match = re.search(r"Flag type detected:\s*(\w+)", prompt)
        flag = flag_match.group(1) if flag_match else "DRIFT"
        if flag == "REVERSAL":
            return {
                "explanation": "The newer decision directly reverses the prior commitment in scope, timing, or direction. Teams with dependent tasks should pause and re-align deliverables immediately."
            }
        if flag == "REPEAT":
            return {
                "explanation": "This topic was re-decided with substantially identical wording to an earlier meeting, signaling stalled execution rather than new alignment."
            }
        return {
            "explanation": "The decision shows measurable scope, budget, or deadline drift relative to the earlier baseline. Review downstream milestones to prevent silent schedule slippage."
        }

    def _extract_commitments(self, prompt: str) -> dict:
        segments = _parse_prompt_segments(prompt)
        commit_re = re.compile(
            r"\b(i'll|i will|i can|we'll|we will|can you|please|need to|look into|check on|submit|deliver|publish|update|draft|run|send|prepare|fix|complete)\b"
        )
        commitments = []
        for seg in segments:
            low = seg["text"].lower()
            if not commit_re.search(low):
                continue
            # Avoid misclassifying pure decision announcements without task ownership
            if low.startswith("let's ") and not any(k in low for k in ("i'll", "can you", "need to")):
                continue
            owner = self._infer_owner(seg["text"], seg["speaker"])
            deadline = self._infer_due_date(seg["text"])
            task = self._clean_task_text(seg["text"])
            deliverable = self._infer_deliverable(seg["text"])
            commitments.append(
                {
                    "task": task,
                    "owner": owner,
                    "deadline": deadline,
                    "deliverable": deliverable,
                    "source_timestamp": seg["start_time"],
                    "source_quote": seg["text"],
                    "segment_index": seg["segment_index"],
                }
            )
        return {"commitments": commitments[:10]}

    def _score_commitment_clarity(self, prompt: str) -> dict:
        task_m = re.search(r'Task:\s*"(.*?)"', prompt)
        owner_m = re.search(r'Owner:\s*"(.*?)"', prompt)
        deadline_m = re.search(r'Deadline:\s*"(.*?)"', prompt)
        deliv_m = re.search(r'Deliverable:\s*"(.*?)"', prompt)
        quote_m = re.search(r'Source quote:\s*"(.*?)"', prompt)

        task = task_m.group(1) if task_m else ""
        owner = owner_m.group(1) if owner_m else ""
        deadline = deadline_m.group(1) if deadline_m else ""
        deliverable = deliv_m.group(1) if deliv_m else task
        quote = quote_m.group(1) if quote_m else task
        low = f"{task} {deliverable} {quote}".lower()

        vague_phrases = (
            "look into", "check on", "explore", "maybe", "if i have time",
            "try to", "think about", "soon", "asap", "stuff", "things",
        )
        matched_vague = [p for p in vague_phrases if p in low]
        missing_owner = not owner or owner.lower() in ("none", "null", "unassigned")
        missing_deadline = not deadline or deadline.lower() in ("none", "null", "tbd")

        if matched_vague:
            spec_score = 6.0
            is_vague = True
            reason = f"Uses non-committal phrasing ('{matched_vague[0]}') without a verifiable deliverable."
        elif len(deliverable.split()) < 3:
            spec_score = 12.0
            is_vague = True
            reason = "Deliverable is too brief to verify completion objectively."
        elif missing_owner or missing_deadline:
            spec_score = 20.0
            is_vague = True
            missing = "owner" if missing_owner else "deadline"
            reason = f"Deliverable is clear, but missing an explicit {missing}."
        else:
            spec_score = 28.0
            is_vague = False
            reason = None

        suggested_rewrite = None
        if is_vague:
            who = owner if not missing_owner else "Owner"
            when = deadline if not missing_deadline else "by Friday 5pm"
            clean_deliv = re.sub(
                r"\b(maybe|i can|try to|look into|check on|if i have time|this week)\b",
                "",
                deliverable,
                flags=re.IGNORECASE,
            ).strip(" .,")
            clean_deliv = clean_deliv or "a written status summary and concrete next steps"
            suggested_rewrite = f"{who} will deliver {clean_deliv} {when}."

        return {
            "specificity_score": spec_score,
            "is_vague": is_vague,
            "reason": reason,
            "suggested_rewrite": suggested_rewrite,
        }

    def _verify_followup(self, prompt: str) -> dict:
        segments = _parse_prompt_segments(prompt)
        if not segments:
            return {
                "status": "Silently Ignored",
                "evidence_segment_index": None,
                "evidence_snippet": "",
                "rationale": "No matching discussion found in the follow-up meeting.",
            }

        done_kw = ("done", "completed", "shipped", "finished", "merged", "published", "submitted", "signed off", "delivered", "closed out", "resolved")
        drop_kw = ("dropped", "cancel", "canceled", "cancelled", "abandoned", "scrapped", "won't do", "not doing", "deprioritized")
        discussed_kw = ("still open", "still haven't", "in progress", "working on", "delayed", "blocked", "reminder", "next week", "push", "revisit", "pending")

        for seg in segments:
            low = seg["text"].lower()
            if any(k in low for k in drop_kw):
                return {
                    "status": "Dropped",
                    "evidence_segment_index": seg["segment_index"],
                    "evidence_snippet": seg["text"],
                    "rationale": f"{seg['speaker']} explicitly dropped or cancelled this commitment.",
                }
            if any(k in low for k in done_kw) and "not " not in low and "haven't" not in low:
                return {
                    "status": "Done",
                    "evidence_segment_index": seg["segment_index"],
                    "evidence_snippet": seg["text"],
                    "rationale": f"{seg['speaker']} confirmed completion of the deliverable.",
                }
            if any(k in low for k in discussed_kw):
                return {
                    "status": "Discussed",
                    "evidence_segment_index": seg["segment_index"],
                    "evidence_snippet": seg["text"],
                    "rationale": f"{seg['speaker']} revisited the commitment without completion.",
                }

        top = segments[0]
        return {
            "status": "Discussed",
            "evidence_segment_index": top["segment_index"],
            "evidence_snippet": top["text"],
            "rationale": f"Commitment topic appeared in {top['speaker']}'s segment.",
        }

    def _generate_minutes(self, prompt: str) -> dict:
        segments = _parse_prompt_segments(prompt)
        if not segments:
            return {
                "attendees": ["Not mentioned"],
                "agenda_topics": [],
                "open_issues": ["Not mentioned"],
                "next_meeting_date": "Not mentioned",
            }

        seen_speakers: list[str] = []
        for s in segments:
            spk = s["speaker"].strip()
            if spk and spk not in seen_speakers:
                seen_speakers.append(spk)
        attendees = seen_speakers if seen_speakers else ["Not mentioned"]

        # Group segments chronologically into concise agenda topics
        topics_order: list[str] = []
        grouped: dict[str, list[dict]] = {}
        for s in segments:
            topic = self._infer_topic(s["text"].lower())
            if topic == "General Decision" and topics_order:
                topic = topics_order[-1]
            if topic not in grouped:
                topics_order.append(topic)
                grouped[topic] = []
            grouped[topic].append(s)

        agenda_topics = []
        for topic in topics_order[:5]:
            segs = grouped[topic]
            start_sec = float(segs[0]["start_time"])
            mins, secs = divmod(int(start_sec), 60)
            ts_str = f"{mins:02d}:{secs:02d}"
            bullets = []
            for s in segs[:4]:
                txt = s["text"].strip().rstrip(".")
                low = txt.lower()
                if any(w in low for w in ("wait", "hold on", "concern", "blocker", "cannot", "can't", "risk")):
                    bullets.append(f"{s['speaker']} raised a concern: \"{txt}\".")
                elif any(w in low for w in ("agree", "sounds good", "approved", "confirmed", "+1", "works for me")):
                    bullets.append(f"{s['speaker']} expressed agreement on the proposal.")
                elif any(w in low for w in ("i'll", "i will", "will ", "can you", "need to")):
                    bullets.append(f"{s['speaker']} addressed an action item: \"{txt}\".")
                else:
                    bullets.append(f"{s['speaker']} stated: \"{txt}\".")
            agenda_topics.append(
                {
                    "topic": topic,
                    "timestamp": ts_str,
                    "start_seconds": start_sec,
                    "discussion_points": bullets,
                }
            )

        open_issues = []
        for s in segments:
            low = s["text"].lower()
            if any(k in low for k in ("blocker", "still open", "haven't finished", "not ready", "concern", "risk", "unverified")) or s["text"].strip().endswith("?"):
                open_issues.append(f"{s['speaker']}: {s['text'].strip()}")
        if not open_issues:
            open_issues = ["Not mentioned"]

        next_meeting_date = "Not mentioned"
        for s in segments:
            m = re.search(
                r"(?:next\s+(?:meeting|sync|check-?in|review)\s*(?:is|on|scheduled\s+for)?\s*[:\-]?\s*)([A-Za-z0-9, /-]{3,40})",
                s["text"],
                re.IGNORECASE,
            )
            if m:
                next_meeting_date = m.group(1).strip(" .")
                break

        return {
            "attendees": attendees,
            "agenda_topics": agenda_topics,
            "open_issues": open_issues[:6],
            "next_meeting_date": next_meeting_date,
        }

    @staticmethod
    def _infer_deliverable(text: str) -> str:
        cleaned = re.sub(
            r"^(?:Okay,?\s*|Sure,?\s*|Yeah,?\s*|Also,?\s*|Reminder that\s*|Maybe\s*|I'll\s*|I will\s*|I can\s*|We need to\s*|[A-Z][a-z]+,\s*can you\s*)",
            "",
            text.strip(),
            flags=re.IGNORECASE,
        )
        cleaned = re.sub(r"\s+by\s+(?:monday|tuesday|wednesday|thursday|friday|tomorrow|next week|eow).*$", "", cleaned, flags=re.IGNORECASE)
        return cleaned.strip(" .?") or text[:120]

    @staticmethod
    def _infer_topic(low: str) -> str:
        mapping = [
            ("launch", "Product Launch"),
            ("release", "Release Schedule"),
            ("budget", "Budget Allocation"),
            ("sso", "SSO Migration"),
            ("security", "Security Audit"),
            ("api", "API v2 Cutover"),
            ("onboard", "Customer Onboarding"),
            ("documentation", "API Documentation"),
        ]
        for kw, topic in mapping:
            if kw in low:
                return topic
        return "General Decision"

    @staticmethod
    def _infer_owner(text: str, speaker: str) -> str | None:
        m = re.search(r"\b([A-Z][a-z]+),?\s+(?:can you|will|please|to)\b", text)
        if m and m.group(1) not in ("We", "Let", "Please", "Can", "This", "That"):
            return m.group(1)
        if re.search(r"\b(i'll|i will|i can)\b", text.lower()):
            return speaker
        return None

    @staticmethod
    def _infer_due_date(text: str) -> str | None:
        m = re.search(
            r"\b(by\s+(?:monday|tuesday|wednesday|thursday|friday|tomorrow|end of week|eow|next week|q[1-4]|\d{4}-\d{2}-\d{2})|before\s+[a-z]+)\b",
            text,
            re.IGNORECASE,
        )
        return m.group(1) if m else None

    @staticmethod
    def _clean_task_text(text: str) -> str:
        cleaned = re.sub(r"^(?:Okay,?\s*|Sure,?\s*|Yeah,?\s*)", "", text.strip(), flags=re.IGNORECASE)
        return cleaned[:220]
