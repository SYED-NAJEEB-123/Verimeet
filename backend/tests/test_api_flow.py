import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.workers.meeting_worker import process_meeting_pipeline


@pytest.mark.asyncio
async def test_public_demo_and_evaluation_endpoints(client: AsyncClient):
    demo_resp = await client.post(
        "/demo/audit",
        json={
            "transcript": (
                "Maya: Let's ship the billing update on Friday.\n"
                "Liam: Wait, the webhook retry bug is still unresolved.\n"
                "Maya: Sounds good, let's lock Friday.\n"
                "Priya: I'll send the QA signoff report by Thursday.\n"
            ),
            "method": "verimeet_full",
        },
    )
    assert demo_resp.status_code == 200
    body = demo_resp.json()
    assert len(body["decisions"]) >= 1
    assert body["decisions"][0]["consensus_label"] == "FALSE_CONSENSUS"
    assert body["action_items"][0]["commitment_type"] == "FIRM"

    eval_resp = await client.get("/evaluation/results")
    assert eval_resp.status_code == 200
    ev = eval_resp.json()
    assert ev["total_examples"] >= 18
    assert len(ev["methods"]) == 3
    assert len(ev["ablations"]) == 4


@pytest.mark.asyncio
async def test_auth_upload_review_confirm_and_search(client: AsyncClient, db_session: AsyncSession):
    reg = await client.post(
        "/auth/register",
        json={
            "email": "lead@verimeet.ai",
            "full_name": "Lead User",
            "password": "password123",
            "role": "Admin",
        },
    )
    assert reg.status_code == 201
    token = reg.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    transcript_bytes = (
        b"Maya: Let's adopt strict JSON validation for all prompts.\n"
        b"Elena: Agreed, works for me.\n"
        b"Liam: Confirmed, +1.\n"
        b"Maya: I'll publish the prompt schema guide by Wednesday.\n"
    )
    up = await client.post(
        "/meetings/upload",
        headers=headers,
        data={"title": "Prompt Engineering Sync", "tags": "AI,Architecture"},
        files={"file": ("sync.txt", transcript_bytes, "text/plain")},
    )
    assert up.status_code == 202
    meeting_id = up.json()["id"]

    await process_meeting_pipeline(db_session, meeting_id)

    review = await client.get(f"/meetings/{meeting_id}/review", headers=headers)
    assert review.status_code == 200
    r_data = review.json()
    assert r_data["status"] == "completed"
    assert len(r_data["decisions"]) >= 1
    assert len(r_data["action_items"]) >= 1

    ai_id = r_data["action_items"][0]["id"]
    confirm = await client.post(
        f"/action-items/{ai_id}/confirm",
        headers=headers,
        json={"action": "confirm", "priority": "High"},
    )
    assert confirm.status_code == 200
    assert confirm.json()["task"]["status"] == "Todo"

    search = await client.get("/search?q=validation", headers=headers)
    assert search.status_code == 200
    assert len(search.json()["decisions"]) >= 1

    md_export = await client.get(f"/meetings/{meeting_id}/export?format=md", headers=headers)
    assert md_export.status_code == 200
    assert "VeriMeet Audit Report" in md_export.text
