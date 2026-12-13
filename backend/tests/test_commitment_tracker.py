import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.services.commitment_tracker_service import compute_rule_clarity
from app.workers.meeting_worker import process_meeting_pipeline


def test_clarity_score_rule_formula():
    clear = compute_rule_clarity(
        owner="Priya",
        deadline="Friday 5pm",
        deliverable="Updated SSO callback runbook PR",
        source_quote="I'll deliver the updated SSO callback runbook PR by Friday 5pm.",
    )
    assert clear["owner_present"] is True
    assert clear["deadline_present"] is True
    assert clear["concrete_deliverable"] is True
    assert clear["rule_score"] == 70.0
    assert clear["vagueness_penalty"] == 0.0

    vague = compute_rule_clarity(
        owner=None,
        deadline=None,
        deliverable="look into it",
        source_quote="I'll look into it soon.",
    )
    assert vague["owner_present"] is False
    assert vague["deadline_present"] is False
    assert vague["concrete_deliverable"] is False
    assert vague["vagueness_penalty"] == 15.0


@pytest.mark.asyncio
async def test_commitment_tracker_api_and_followup_flow(
    client: AsyncClient, db_session: AsyncSession
):
    reg = await client.post(
        "/auth/register",
        json={
            "email": "tracker@verimeet.ai",
            "full_name": "Tracker Lead",
            "password": "password123",
            "role": "Admin",
        },
    )
    assert reg.status_code == 201
    headers = {"Authorization": f"Bearer {reg.json()['access_token']}"}

    # Create a series
    s_resp = await client.post(
        "/series",
        headers=headers,
        json={"name": "Weekly Infra Sync", "description": "Core platform follow-through"},
    )
    assert s_resp.status_code == 201
    series_id = s_resp.json()["id"]

    # Upload Meeting 1 with clear + vague commitments
    m1_txt = (
        b"Maya: Let's ship the telemetry exporter on Friday.\n"
        b"Elena: Agreed, works for me.\n"
        b"Liam: Confirmed, +1.\n"
        b"Priya: I'll publish the telemetry exporter runbook by Thursday.\n"
        b"Noah: Maybe I'll look into the legacy webhook alerts soon.\n"
        b"Marcus: I'll prepare the billing migration checklist by Monday.\n"
    )
    up1 = await client.post(
        "/meetings/upload",
        headers=headers,
        data={"title": "Infra Sync #1", "series_id": str(series_id)},
        files={"file": ("m1.txt", m1_txt, "text/plain")},
    )
    assert up1.status_code == 202
    m1_id = up1.json()["id"]
    await process_meeting_pipeline(db_session, m1_id)

    # Explicit extract endpoint
    ext_resp = await client.post(
        f"/meetings/{m1_id}/commitments/extract", headers=headers
    )
    assert ext_resp.status_code == 200
    items = ext_resp.json()
    assert len(items) >= 2
    vague_items = [c for c in items if c["is_vague"]]
    assert len(vague_items) >= 1
    assert vague_items[0]["vague_reason"]
    assert vague_items[0]["suggested_rewrite"]

    # Upload Meeting 2 in same series confirming 1 done, 1 dropped, 1 silently ignored
    m2_txt = (
        b"Priya: The telemetry exporter runbook is done and published.\n"
        b"Marcus: We dropped the billing migration checklist for this quarter.\n"
    )
    up2 = await client.post(
        "/meetings/upload",
        headers=headers,
        data={"title": "Infra Sync #2", "series_id": str(series_id)},
        files={"file": ("m2.txt", m2_txt, "text/plain")},
    )
    assert up2.status_code == 202
    m2_id = up2.json()["id"]
    await process_meeting_pipeline(db_session, m2_id)

    fu_resp = await client.post(
        f"/meetings/{m2_id}/followup-check", headers=headers
    )
    assert fu_resp.status_code == 200
    fu_data = fu_resp.json()
    assert fu_data["series_id"] == series_id

    series_resp = await client.get(
        f"/series/{series_id}/commitments", headers=headers
    )
    assert series_resp.status_code == 200
    s_data = series_resp.json()
    statuses = {c["status"] for c in s_data["commitments"]}
    assert "Done" in statuses
    assert "Dropped" in statuses
    assert s_data["follow_through_rate"] > 0.0
    assert len(s_data["decisions_with_followthrough"]) >= 1
    assert "agreement_was_real" in s_data["decisions_with_followthrough"][0]
    assert "followed_through_status" in s_data["decisions_with_followthrough"][0]


@pytest.mark.asyncio
async def test_commitment_tracker_error_handling(client: AsyncClient, db_session: AsyncSession):
    reg = await client.post(
        "/auth/register",
        json={
            "email": "err@verimeet.ai",
            "full_name": "Err User",
            "password": "password123",
            "role": "Member",
        },
    )
    headers = {"Authorization": f"Bearer {reg.json()['access_token']}"}

    assert (await client.post("/meetings/9999/commitments/extract", headers=headers)).status_code == 404
    assert (await client.get("/series/9999/commitments", headers=headers)).status_code == 404

    up = await client.post(
        "/meetings/upload",
        headers=headers,
        data={"title": "Standalone Meeting"},
        files={"file": ("standalone.txt", b"Maya: I'll send the spec by Friday.\n", "text/plain")},
    )
    m_id = up.json()["id"]
    await process_meeting_pipeline(db_session, m_id)

    fu_err = await client.post(f"/meetings/{m_id}/followup-check", headers=headers)
    assert fu_err.status_code == 400
