from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.action_item import ActionItem
from app.models.decision import Decision
from app.models.meeting import Meeting
from app.models.summary import Summary
from app.models.task import Task
from app.models.transcript import TranscriptSegment


class SearchService:
    """Full-text search across transcripts, summaries, decisions, and tasks with filters."""

    async def search(
        self,
        db: AsyncSession,
        q: str = "",
        owner: str | None = None,
        status: str | None = None,
        tag: str | None = None,
        date_from: str | None = None,
        date_to: str | None = None,
    ) -> dict:
        query = q.strip().lower()
        meetings_stmt = (
            select(Meeting)
            .options(
                selectinload(Meeting.tags),
                selectinload(Meeting.summary),
                selectinload(Meeting.segments),
                selectinload(Meeting.decisions),
                selectinload(Meeting.action_items),
            )
            .order_by(Meeting.meeting_date.desc())
        )
        meetings = list((await db.execute(meetings_stmt)).scalars().all())
        tasks = list((await db.execute(select(Task))).scalars().all())

        # Filter meetings by date/tag
        filtered_meetings: list[Meeting] = []
        for m in meetings:
            m_date = m.meeting_date.strftime("%Y-%m-%d")
            if date_from and m_date < date_from:
                continue
            if date_to and m_date > date_to:
                continue
            if tag and not any(t.name.lower() == tag.lower() for t in m.tags):
                continue
            filtered_meetings.append(m)

        allowed_meeting_ids = {m.id for m in filtered_meetings}
        meeting_hits = []
        transcript_hits = []
        decision_hits = []
        task_hits = []

        for m in filtered_meetings:
            summary_text = m.summary.overview if m.summary else ""
            if not query or query in m.title.lower() or query in summary_text.lower():
                meeting_hits.append(
                    {
                        "meeting_id": m.id,
                        "title": m.title,
                        "meeting_date": m.meeting_date.isoformat(),
                        "summary": summary_text,
                        "tags": [t.name for t in m.tags],
                    }
                )

            if query:
                for seg in m.segments:
                    if query in seg.text.lower() or query in seg.speaker.lower():
                        transcript_hits.append(
                            {
                                "meeting_id": m.id,
                                "meeting_title": m.title,
                                "segment_index": seg.segment_index,
                                "speaker": seg.speaker,
                                "timestamp_start": seg.start_time,
                                "text": seg.text,
                            }
                        )

            for d in m.decisions:
                if status and d.consensus_label.lower() != status.lower():
                    continue
                if not query or query in d.statement.lower() or query in d.topic.lower() or query in d.source_quote.lower():
                    decision_hits.append(
                        {
                            "decision_id": d.id,
                            "meeting_id": m.id,
                            "meeting_title": m.title,
                            "topic": d.topic,
                            "statement": d.statement,
                            "consensus_label": d.consensus_label,
                            "consensus_score": d.consensus_score,
                            "timestamp_start": d.timestamp_start,
                        }
                    )

        for t in tasks:
            if t.meeting_id and t.meeting_id not in allowed_meeting_ids:
                continue
            if owner and (not t.owner_name or owner.lower() not in t.owner_name.lower()):
                continue
            if status and t.status.lower() != status.lower():
                continue
            if not query or query in t.title.lower() or query in t.description.lower() or (t.owner_name and query in t.owner_name.lower()):
                task_hits.append(
                    {
                        "task_id": t.id,
                        "meeting_id": t.meeting_id,
                        "title": t.title,
                        "owner_name": t.owner_name,
                        "status": t.status,
                        "priority": t.priority,
                        "is_zombie": t.is_zombie,
                    }
                )

        return {
            "query": q,
            "meetings": meeting_hits[:25],
            "transcripts": transcript_hits[:40],
            "decisions": decision_hits[:40],
            "tasks": task_hits[:40],
        }
