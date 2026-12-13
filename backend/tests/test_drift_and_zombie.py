from datetime import datetime, timedelta, timezone
import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.action_item import ActionItem
from app.models.decision import Decision
from app.models.meeting import Meeting
from app.providers.mock_llm_provider import MockLLMProvider
from app.repositories.meeting_repo import MeetingRepository
from app.services.drift_service import DriftService
from app.services.zombie_service import ZombieService


@pytest.mark.asyncio
async def test_decision_reversal_and_zombie_escalation(db_session: AsyncSession):
    llm = MockLLMProvider()
    now = datetime.now(timezone.utc)

    m1 = Meeting(
        title="Meeting 1",
        meeting_date=now - timedelta(days=7),
        source_type="transcript",
        original_filename="m1.txt",
        status="completed",
        progress=100,
        status_message="Done",
    )
    db_session.add(m1)
    await db_session.flush()

    d1_stmt = "Launch the customer portal on Friday."
    d1 = Decision(
        meeting_id=m1.id,
        topic="Customer Portal Launch",
        statement=d1_stmt,
        source_quote=d1_stmt,
        embedding=await llm.embed(f"Customer Portal Launch: {d1_stmt}"),
        consensus_label="FALSE_CONSENSUS",
        consensus_score=40.0,
    )
    a1 = ActionItem(
        meeting_id=m1.id,
        task_text="Update the SSO callback runbook",
        owner="Priya",
        source_quote="I'll update the SSO callback runbook.",
        embedding=await llm.embed("Update the SSO callback runbook"),
    )
    db_session.add_all([d1, a1])
    await db_session.commit()

    m2 = Meeting(
        title="Meeting 2",
        meeting_date=now,
        source_type="transcript",
        original_filename="m2.txt",
        status="completed",
        progress=100,
        status_message="Done",
    )
    db_session.add(m2)
    await db_session.flush()

    d2_stmt = "Cancel the customer portal launch and postpone it to Q4."
    d2 = Decision(
        meeting_id=m2.id,
        topic="Customer Portal Launch",
        statement=d2_stmt,
        source_quote=d2_stmt,
        embedding=await llm.embed(f"Customer Portal Launch: {d2_stmt}"),
        consensus_label="EXPLICIT",
        consensus_score=82.0,
    )
    a2 = ActionItem(
        meeting_id=m2.id,
        task_text="Update the SSO callback runbook",
        owner="Priya",
        source_quote="We still need to update the SSO callback runbook.",
        embedding=await llm.embed("Update the SSO callback runbook"),
    )
    db_session.add_all([d2, a2])
    await db_session.commit()

    loaded_m2 = await MeetingRepository().get_by_id(db_session, m2.id)
    assert loaded_m2 is not None

    flags = await DriftService(llm).evaluate_meeting_decisions(db_session, loaded_m2)
    assert len(flags) == 1
    assert flags[0].flag_type == "REVERSAL"

    zombies = await ZombieService().detect_zombies_for_meeting(db_session, loaded_m2)
    assert len(zombies) == 1
    assert zombies[0].is_zombie is True
    assert zombies[0].occurrence_count >= 2
