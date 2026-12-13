from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.action_item import ActionItem
from app.models.decision import Decision, DecisionFlag
from app.models.meeting import Meeting
from app.models.task import Task
from app.schemas.dashboard import (
    DashboardOverviewOut,
    MeetingEffectivenessMetric,
    TeamTrendPoint,
)


class DashboardService:
    """Feature E: Meeting Effectiveness Dashboard & Team Commitment Integrity Analytics."""

    async def get_overview(self, db: AsyncSession) -> DashboardOverviewOut:
        meetings = list(
            (
                await db.execute(
                    select(Meeting)
                    .options(
                        selectinload(Meeting.summary),
                        selectinload(Meeting.decisions).selectinload(Decision.flags),
                        selectinload(Meeting.action_items),
                        selectinload(Meeting.segments),
                    )
                    .order_by(Meeting.meeting_date.asc())
                )
            )
            .scalars()
            .all()
        )
        tasks = list((await db.execute(select(Task))).scalars().all())

        per_meeting: list[MeetingEffectivenessMetric] = []
        trend_points: list[TeamTrendPoint] = []
        all_grounding: list[float] = []
        all_consensus: list[float] = []
        decisions_at_risk: list[dict] = []
        zombie_tasks: list[dict] = []

        for m in meetings:
            dur_min = max(1.0, (m.duration_seconds or 60.0) / 60.0)
            dec_count = len(m.decisions)
            density = round((dec_count / dur_min) * 10.0, 2)  # decisions per 10 mins

            ai_total = len(m.action_items)
            firm_count = sum(1 for a in m.action_items if a.commitment_type == "FIRM")
            clarity_pct = round((firm_count / ai_total) * 100.0, 1) if ai_total else 100.0

            g_scores = [d.grounding_score for d in m.decisions] + [
                a.grounding_score for a in m.action_items
            ]
            avg_g = round(sum(g_scores) / len(g_scores), 1) if g_scores else 100.0
            all_grounding.extend(g_scores)

            c_scores = [d.consensus_score for d in m.decisions]
            avg_c = round(sum(c_scores) / len(c_scores), 1) if c_scores else 100.0
            all_consensus.extend(c_scores)

            drift_cnt = sum(len(d.flags) for d in m.decisions)
            fc_cnt = sum(1 for d in m.decisions if d.consensus_label == "FALSE_CONSENSUS")
            z_cnt = sum(1 for a in m.action_items if a.is_zombie)

            talk_share = m.summary.talk_time_share if m.summary else {}

            per_meeting.append(
                MeetingEffectivenessMetric(
                    meeting_id=m.id,
                    title=m.title,
                    meeting_date=m.meeting_date.strftime("%Y-%m-%d"),
                    decision_density=density,
                    action_item_clarity_pct=clarity_pct,
                    avg_grounding_score=avg_g,
                    avg_consensus_score=avg_c,
                    drift_flag_count=drift_cnt,
                    false_consensus_count=fc_cnt,
                    zombie_count=z_cnt,
                    talk_time_share=talk_share,
                )
            )

            # Collect Decisions at Risk
            for d in m.decisions:
                if d.consensus_label in ("FALSE_CONSENSUS", "CONTESTED"):
                    unresolved = [
                        {
                            "speaker": o.speaker,
                            "quote": o.quote,
                            "timestamp_start": o.timestamp_start,
                            "resolution_status": o.resolution_status,
                        }
                        for o in d.objections
                        if o.resolution_status == "ignored"
                    ]
                    decisions_at_risk.append(
                        {
                            "decision_id": d.id,
                            "meeting_id": m.id,
                            "meeting_title": m.title,
                            "topic": d.topic,
                            "statement": d.statement,
                            "consensus_label": d.consensus_label,
                            "consensus_score": d.consensus_score,
                            "timestamp_start": d.timestamp_start,
                            "unresolved_objections": unresolved,
                        }
                    )

            # Meeting-level trend point for Commitment Integrity
            m_tasks = [t for t in tasks if t.meeting_id == m.id]
            firm_tasks = [t for t in m_tasks if t.commitment_type == "FIRM"]
            completed_on_time = sum(
                1 for t in firm_tasks if t.status == "Done" and (t.completed_on_time is not False)
            )
            ci_score = (
                round((completed_on_time / len(firm_tasks)) * 100.0, 1)
                if firm_tasks
                else round(clarity_pct, 1)
            )
            trend_points.append(
                TeamTrendPoint(
                    period=m.meeting_date.strftime("%b %d"),
                    commitment_integrity_score=ci_score,
                    avg_consensus_score=avg_c,
                    firm_commitments=len(firm_tasks),
                    completed_on_time=completed_on_time,
                )
            )

        # Zombie tasks from tasks table + unconfirmed zombie action items
        seen_titles: set[str] = set()
        for t in tasks:
            if t.is_zombie and t.status != "Done":
                seen_titles.add(t.title.lower())
                zombie_tasks.append(
                    {
                        "id": t.id,
                        "source": "task",
                        "title": t.title,
                        "owner": t.owner_name,
                        "priority": t.priority,
                        "status": t.status,
                        "occurrence_count": t.occurrence_count,
                        "meeting_id": t.meeting_id,
                    }
                )
        for m in meetings:
            for a in m.action_items:
                if a.is_zombie and a.task_text.lower() not in seen_titles:
                    seen_titles.add(a.task_text.lower())
                    zombie_tasks.append(
                        {
                            "id": a.id,
                            "source": "action_item",
                            "title": a.task_text,
                            "owner": a.owner,
                            "priority": "High",
                            "status": a.review_status,
                            "occurrence_count": a.occurrence_count,
                            "meeting_id": m.id,
                        }
                    )

        firm_all = [t for t in tasks if t.commitment_type == "FIRM"]
        firm_done_on_time = sum(
            1 for t in firm_all if t.status == "Done" and (t.completed_on_time is not False)
        )
        overall_ci = (
            round((firm_done_on_time / len(firm_all)) * 100.0, 1) if firm_all else 0.0
        )

        return DashboardOverviewOut(
            total_meetings=len(meetings),
            total_decisions=sum(len(m.decisions) for m in meetings),
            decisions_at_risk_count=len(decisions_at_risk),
            zombie_tasks_count=len(zombie_tasks),
            commitment_integrity_score=overall_ci,
            avg_grounding_score=round(sum(all_grounding) / len(all_grounding), 1)
            if all_grounding
            else 0.0,
            avg_consensus_score=round(sum(all_consensus) / len(all_consensus), 1)
            if all_consensus
            else 0.0,
            per_meeting_metrics=per_meeting,
            team_trend=trend_points,
            zombie_tasks=zombie_tasks,
            decisions_at_risk=decisions_at_risk,
        )
