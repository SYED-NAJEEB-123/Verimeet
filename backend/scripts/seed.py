"""Seed script creating demo users and 4 sample meetings demonstrating:
1. False consensus (unresolved objections ignored)
2. Soft & Assigned-by-Others commitments
3. Decision drift & decision reversal across meetings
4. Zombie tasks recurring across meetings (2+ meetings)
"""

import asyncio
from datetime import datetime, timedelta, timezone
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import AsyncSessionLocal, init_db
from app.core.security import hash_password
from app.models.action_item import ActionItem
from app.models.consensus import Objection, StanceTag
from app.models.decision import Decision
from app.models.meeting import Meeting
from app.models.series import Series
from app.models.summary import Summary
from app.models.task import Task
from app.models.transcript import TranscriptSegment
from app.models.user import User
from app.providers.mock_llm_provider import MockLLMProvider
from app.repositories.meeting_repo import MeetingRepository
from app.services.commitment_service import CommitmentService
from app.services.commitment_tracker_service import CommitmentTrackerService
from app.services.consensus_service import ConsensusService
from app.services.drift_service import DriftService
from app.services.grounding_service import GroundingService
from app.services.minutes_service import MinutesService
from app.services.transcript_parser import ParsedSegment, TranscriptParserService
from app.services.zombie_service import ZombieService


SAMPLE_MEETINGS = [
    {
        "title": "Q3 Customer Portal Launch Sync",
        "days_ago": 21,
        "tags": ["Product Launch", "Engineering", "Q3"],
        "overview": "Team reviewed customer portal launch readiness. Maya declared Friday launch locked despite unresolved SSO and load-testing objections.",
        "topics": ["Customer Portal Launch", "SSO Migration", "Billing Load Test"],
        "segments": [
            ("Maya", 0.0, 8.0, "Let's launch the customer portal to all beta accounts on Friday."),
            ("Liam", 8.0, 16.0, "Wait, the SSO token refresh bug in staging is still a blocker for enterprise logins."),
            ("Noah", 16.0, 24.0, "I'm also concerned we haven't run billing load tests yet."),
            ("Maya", 24.0, 32.0, "Sounds good, let's lock Friday launch and move on to marketing."),
            ("Priya", 32.0, 40.0, "I'll update the SSO callback runbook by Thursday afternoon."),
            ("Noah", 40.0, 48.0, "Maybe I can try to draft the launch changelog if I have time this week."),
        ],
        "decisions": [
            {
                "topic": "Customer Portal Launch",
                "statement": "Launch the customer portal to all beta accounts on Friday.",
                "source_quote": "Let's launch the customer portal to all beta accounts on Friday.",
                "speaker": "Maya",
                "segment_index": 0,
            }
        ],
        "action_items": [
            {
                "task": "Update the SSO callback runbook",
                "owner": "Priya",
                "due_date": "Thursday afternoon",
                "source_quote": "I'll update the SSO callback runbook by Thursday afternoon.",
                "speaker": "Priya",
                "segment_index": 4,
            },
            {
                "task": "Draft the launch changelog",
                "owner": "Noah",
                "due_date": None,
                "source_quote": "Maybe I can try to draft the launch changelog if I have time this week.",
                "speaker": "Noah",
                "segment_index": 5,
            },
        ],
    },
    {
        "title": "Infrastructure & Security Architecture Review",
        "days_ago": 14,
        "tags": ["Infrastructure", "Security", "Q3"],
        "overview": "Team agreed explicitly on pgvector for meeting memory and Q3 infra budget at $45k. SSO callback runbook remained incomplete.",
        "topics": ["Vector Database", "Infrastructure Budget", "SSO Migration"],
        "segments": [
            ("Elena", 0.0, 8.0, "I propose we adopt PostgreSQL pgvector for decision embeddings."),
            ("Marcus", 8.0, 15.0, "Agreed, works for me and keeps operations simple."),
            ("Priya", 15.0, 22.0, "Confirmed, +1 from infrastructure."),
            ("Elena", 22.0, 27.0, "Great, moving on to the next agenda item."),
            ("Marcus", 27.0, 35.0, "Let's freeze the Q3 infrastructure budget at $45k."),
            ("Elena", 35.0, 43.0, "Wait, does $45k cover the staging GPU cluster?"),
            ("Marcus", 43.0, 51.0, "Yes, fixed that—staging GPU is included in line 4."),
            ("Elena", 51.0, 58.0, "Fair enough, approved."),
            ("Priya", 58.0, 66.0, "Also, we still need to update the SSO callback runbook from last week."),
        ],
        "decisions": [
            {
                "topic": "Vector Database",
                "statement": "Adopt PostgreSQL pgvector for decision embeddings.",
                "source_quote": "I propose we adopt PostgreSQL pgvector for decision embeddings.",
                "speaker": "Elena",
                "segment_index": 0,
            },
            {
                "topic": "Infrastructure Budget",
                "statement": "Freeze Q3 infrastructure budget at $45k.",
                "source_quote": "Let's freeze the Q3 infrastructure budget at $45k.",
                "speaker": "Marcus",
                "segment_index": 4,
            },
        ],
        "action_items": [
            {
                "task": "Update the SSO callback runbook",
                "owner": "Priya",
                "due_date": "Next Monday",
                "source_quote": "Also, we still need to update the SSO callback runbook from last week.",
                "speaker": "Priya",
                "segment_index": 8,
            }
        ],
    },
    {
        "title": "Enterprise Readiness & Scope Checkpoint",
        "days_ago": 7,
        "tags": ["Enterprise", "Product Launch", "Budget"],
        "overview": "Launch target drifted from Friday to next Tuesday and Q3 infrastructure budget expanded from $45k to $60k. Liam was assigned load testing without acceptance.",
        "topics": ["Customer Portal Launch", "Infrastructure Budget", "Load Testing"],
        "segments": [
            ("Maya", 0.0, 9.0, "Let's move the customer portal launch from Friday to next Tuesday so QA finishes."),
            ("Noah", 9.0, 17.0, "Works for me, Tuesday gives us breathing room."),
            ("Priya", 17.0, 25.0, "Agreed, let's lock Tuesday."),
            ("Marcus", 25.0, 34.0, "We need to expand the Q3 infrastructure budget from $45k to $60k for enterprise failover."),
            ("Elena", 34.0, 42.0, "Confirmed, +1 on the $60k budget."),
            ("Maya", 42.0, 50.0, "Liam, can you run the full enterprise load test suite by Monday?"),
            ("Priya", 50.0, 58.0, "Reminder that update the SSO callback runbook is still open."),
        ],
        "decisions": [
            {
                "topic": "Customer Portal Launch",
                "statement": "Move the customer portal launch from Friday to next Tuesday.",
                "source_quote": "Let's move the customer portal launch from Friday to next Tuesday so QA finishes.",
                "speaker": "Maya",
                "segment_index": 0,
            },
            {
                "topic": "Infrastructure Budget",
                "statement": "Expand the Q3 infrastructure budget from $45k to $60k for enterprise failover.",
                "source_quote": "We need to expand the Q3 infrastructure budget from $45k to $60k for enterprise failover.",
                "speaker": "Marcus",
                "segment_index": 3,
            },
        ],
        "action_items": [
            {
                "task": "Run full enterprise load test suite",
                "owner": "Liam",
                "due_date": "Monday",
                "source_quote": "Liam, can you run the full enterprise load test suite by Monday?",
                "speaker": "Maya",
                "segment_index": 5,
            },
            {
                "task": "Update the SSO callback runbook",
                "owner": "Priya",
                "due_date": None,
                "source_quote": "Reminder that update the SSO callback runbook is still open.",
                "speaker": "Priya",
                "segment_index": 6,
            },
        ],
    },
    {
        "title": "Executive Go/No-Go Launch Review",
        "days_ago": 1,
        "tags": ["Executive", "Product Launch", "Security"],
        "overview": "Security audit findings forced a full reversal of the customer portal launch. SSO callback runbook reappeared for the fourth time.",
        "topics": ["Customer Portal Launch", "SOC2 Audit", "SSO Migration"],
        "segments": [
            ("Elena", 0.0, 9.0, "Based on today's pentest, we must cancel the customer portal launch and postpone it to Q4."),
            ("Liam", 9.0, 17.0, "Agreed, canceling the launch now protects enterprise customer data."),
            ("Maya", 17.0, 25.0, "Confirmed, we will reverse the Tuesday launch decision and target Q4."),
            ("Marcus", 25.0, 34.0, "I'll submit the SOC2 remediation plan to auditors by Friday at 5pm."),
            ("Liam", 34.0, 40.0, "The full enterprise load test suite is done and passed on staging."),
            ("Priya", 40.0, 48.0, "We still haven't finished update the SSO callback runbook—it's been four meetings."),
        ],
        "decisions": [
            {
                "topic": "Customer Portal Launch",
                "statement": "Cancel the customer portal launch and postpone it to Q4 until SOC2 audit passes.",
                "source_quote": "Based on today's pentest, we must cancel the customer portal launch and postpone it to Q4.",
                "speaker": "Elena",
                "segment_index": 0,
            }
        ],
        "action_items": [
            {
                "task": "Submit the SOC2 remediation plan to auditors",
                "owner": "Marcus",
                "due_date": "Friday 5pm",
                "source_quote": "I'll submit the SOC2 remediation plan to auditors by Friday at 5pm.",
                "speaker": "Marcus",
                "segment_index": 3,
            },
            {
                "task": "Update the SSO callback runbook",
                "owner": "Priya",
                "due_date": None,
                "source_quote": "We still haven't finished update the SSO callback runbook—it's been four meetings.",
                "speaker": "Priya",
                "segment_index": 4,
            },
        ],
    },
]


async def seed_database(db: AsyncSession) -> None:
    existing_users = (await db.execute(select(User))).scalars().all()
    if not existing_users:
        admin = User(
            email="admin@verimeet.ai",
            full_name="Maya Lin (Admin)",
            hashed_password=hash_password("verimeet123"),
            role="Admin",
        )
        member = User(
            email="member@verimeet.ai",
            full_name="Liam Chen (Member)",
            hashed_password=hash_password("verimeet123"),
            role="Member",
        )
        db.add_all([admin, member])
        await db.flush()
    else:
        admin = next((u for u in existing_users if u.role == "Admin"), existing_users[0])

    existing_meetings = (await db.execute(select(Meeting))).scalars().all()
    if existing_meetings:
        print(f"Database already contains {len(existing_meetings)} meetings; skipping seed.")
        return

    repo = MeetingRepository()
    llm = MockLLMProvider()
    grounding_svc = GroundingService()
    commitment_svc = CommitmentService()
    consensus_svc = ConsensusService(llm)
    drift_svc = DriftService(llm)
    zombie_svc = ZombieService()
    tracker_svc = CommitmentTrackerService(llm=llm)
    minutes_svc = MinutesService(llm=llm)

    default_series = Series(
        name="Product & Platform Sync",
        description="Weekly engineering, security, and launch readiness series.",
    )
    db.add(default_series)
    await db.flush()

    now = datetime.now(timezone.utc)

    for idx, spec in enumerate(SAMPLE_MEETINGS):
        m_date = now - timedelta(days=spec["days_ago"])
        parsed_segs = [
            ParsedSegment(i, spk, start, end, txt)
            for i, (spk, start, end, txt) in enumerate(spec["segments"])
        ]
        duration = max(s.end_time for s in parsed_segs)
        meeting = Meeting(
            title=spec["title"],
            meeting_date=m_date,
            source_type="transcript",
            original_filename=f"sample_meeting_{idx+1}.txt",
            duration_seconds=duration,
            series_id=default_series.id,
            status="completed",
            progress=100,
            status_message="Audit complete",
            created_by_id=admin.id,
        )
        meeting.tags = await repo.get_or_create_tags(db, spec["tags"])
        db.add(meeting)
        await db.flush()

        for seg in parsed_segs:
            db.add(
                TranscriptSegment(
                    meeting_id=meeting.id,
                    segment_index=seg.segment_index,
                    speaker=seg.speaker,
                    start_time=seg.start_time,
                    end_time=seg.end_time,
                    text=seg.text,
                )
            )
        await db.flush()

        db.add(
            Summary(
                meeting_id=meeting.id,
                overview=spec["overview"],
                key_topics=spec["topics"],
                talk_time_share=TranscriptParserService.compute_talk_time_share(parsed_segs),
            )
        )
        await db.flush()

        meeting = await repo.get_by_id(db, meeting.id)
        assert meeting is not None

        for d_spec in spec["decisions"]:
            g = grounding_svc.verify_quote(
                d_spec["source_quote"], meeting.segments, d_spec["segment_index"]
            )
            c = await consensus_svc.analyze_decision(
                decision_statement=d_spec["statement"],
                decision_segment_index=g.matched_segment_index,
                segments=meeting.segments,
                method="verimeet_full",
            )
            emb = await llm.embed(f"{d_spec['topic']}: {d_spec['statement']}")
            dec = Decision(
                meeting_id=meeting.id,
                topic=d_spec["topic"],
                statement=d_spec["statement"],
                source_quote=d_spec["source_quote"],
                speaker=d_spec["speaker"],
                segment_index=g.matched_segment_index,
                timestamp_start=g.timestamp_start,
                timestamp_end=g.timestamp_end,
                evidence_span=g.evidence_span,
                grounding_score=g.grounding_score,
                possible_hallucination=g.possible_hallucination,
                consensus_label=c.consensus_label,
                consensus_score=c.consensus_score,
                consensus_breakdown=c.breakdown,
                embedding=emb,
                review_status="confirmed",
            )
            db.add(dec)
            await db.flush()

            for st in c.stances:
                db.add(
                    StanceTag(
                        decision_id=dec.id,
                        segment_index=st["segment_index"],
                        speaker=st["speaker"],
                        timestamp_start=st["timestamp_start"],
                        quote=st["quote"],
                        stance=st["stance"],
                        hedging_score=st["hedging_score"],
                        rationale=st["rationale"],
                    )
                )
            for ob in c.objections:
                db.add(
                    Objection(
                        decision_id=dec.id,
                        segment_index=ob["segment_index"],
                        speaker=ob["speaker"],
                        timestamp_start=ob["timestamp_start"],
                        quote=ob["quote"],
                        resolution_status=ob["resolution_status"],
                        resolved_by_segment_index=ob["resolved_by_segment_index"],
                        explanation=ob["explanation"],
                    )
                )

        for a_spec in spec["action_items"]:
            g = grounding_svc.verify_quote(
                a_spec["source_quote"], meeting.segments, a_spec["segment_index"]
            )
            cm = commitment_svc.assess(
                task_text=a_spec["task"],
                owner=a_spec["owner"],
                due_date=a_spec["due_date"],
                source_quote=a_spec["source_quote"],
                speaker=a_spec["speaker"],
                segment_index=g.matched_segment_index,
                segments=meeting.segments,
            )
            emb = await llm.embed(a_spec["task"])
            ai = ActionItem(
                meeting_id=meeting.id,
                task_text=a_spec["task"],
                owner=a_spec["owner"],
                due_date_text=a_spec["due_date"],
                source_quote=a_spec["source_quote"],
                speaker=a_spec["speaker"],
                segment_index=g.matched_segment_index,
                timestamp_start=g.timestamp_start,
                timestamp_end=g.timestamp_end,
                evidence_span=g.evidence_span,
                grounding_score=g.grounding_score,
                possible_hallucination=g.possible_hallucination,
                commitment_type=cm.commitment_type,
                confidence=cm.confidence,
                needs_clarification=cm.needs_clarification,
                commitment_signals=cm.signals,
                embedding=emb,
                review_status="confirmed" if cm.commitment_type == "FIRM" else "pending",
            )
            db.add(ai)
            await db.flush()

            # Create tasks for firm commitments and first zombie occurrence
            if cm.commitment_type == "FIRM" or (idx == 0 and "SSO" in a_spec["task"]):
                done = idx == 3 and "SOC2" in a_spec["task"]
                db.add(
                    Task(
                        action_item_id=ai.id,
                        meeting_id=meeting.id,
                        owner_name=ai.owner,
                        title=ai.task_text,
                        description=f"Evidence ({ai.timestamp_start:.1f}s): \"{ai.source_quote}\"",
                        status="Done" if done else "In Progress" if idx == 0 else "Todo",
                        priority="Medium",
                        due_date=ai.due_date_text,
                        commitment_type=ai.commitment_type,
                        commitment_confidence=ai.confidence,
                        completed_on_time=True if done else None,
                    )
                )

        await db.flush()
        meeting = await repo.get_by_id(db, meeting.id)
        assert meeting is not None
        await drift_svc.evaluate_meeting_decisions(db, meeting)
        await zombie_svc.detect_zombies_for_meeting(db, meeting)
        await tracker_svc.extract_commitments(db, meeting)
        if idx > 0:
            await tracker_svc.run_followup_check(db, meeting)
        meeting = await repo.get_by_id(db, meeting.id)
        assert meeting is not None
        await minutes_svc.generate_minutes(db, meeting)
        await db.commit()

    print("Seeded 4 sample meetings, users, drift flags, and zombie tasks.")


async def main() -> None:
    await init_db()
    async with AsyncSessionLocal() as db:
        await seed_database(db)


if __name__ == "__main__":
    asyncio.run(main())
