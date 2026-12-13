from pydantic import BaseModel


class MeetingEffectivenessMetric(BaseModel):
    meeting_id: int
    title: str
    meeting_date: str
    decision_density: float
    action_item_clarity_pct: float
    avg_grounding_score: float
    avg_consensus_score: float
    drift_flag_count: int
    false_consensus_count: int
    zombie_count: int
    talk_time_share: dict[str, float]


class TeamTrendPoint(BaseModel):
    period: str
    commitment_integrity_score: float
    avg_consensus_score: float
    firm_commitments: int
    completed_on_time: int


class DashboardOverviewOut(BaseModel):
    total_meetings: int
    total_decisions: int
    decisions_at_risk_count: int
    zombie_tasks_count: int
    commitment_integrity_score: float
    avg_grounding_score: float
    avg_consensus_score: float
    per_meeting_metrics: list[MeetingEffectivenessMetric]
    team_trend: list[TeamTrendPoint]
    zombie_tasks: list[dict]
    decisions_at_risk: list[dict]
