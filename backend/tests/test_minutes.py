from io import BytesIO
from docx import Document
import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.workers.meeting_worker import process_meeting_pipeline


@pytest.mark.asyncio
async def test_minutes_generation_from_audio_and_exports(
    client: AsyncClient, db_session: AsyncSession
):
    reg = await client.post(
        "/auth/register",
        json={
            "email": "mom@verimeet.ai",
            "full_name": "MoM Lead",
            "password": "password123",
            "role": "Admin",
        },
    )
    assert reg.status_code == 201
    headers = {"Authorization": f"Bearer {reg.json()['access_token']}"}

    # Upload audio file (reuses audio -> FFmpeg -> Whisper/Mock STT -> Consensus + Commitments -> MoM)
    up = await client.post(
        "/meetings/upload",
        headers=headers,
        data={"title": "Portal Audio Sync", "tags": "Audio,Launch"},
        files={"file": ("sync.wav", b"RIFF0000WAVEfmt mock", "audio/wav")},
    )
    assert up.status_code == 202
    meeting_id = up.json()["id"]
    await process_meeting_pipeline(db_session, meeting_id)

    gen = await client.post(f"/meetings/{meeting_id}/minutes/generate", headers=headers)
    assert gen.status_code == 200
    mom = gen.json()["content"]

    assert mom["title"] == "Portal Audio Sync"
    assert set(["Maya", "Liam", "Priya"]).issubset(set(mom["attendees"]))
    assert mom["next_meeting_date"] == "Not mentioned"
    assert len(mom["agenda_topics"]) >= 1
    assert len(mom["decisions"]) >= 1
    assert "FALSE CONSENSUS" in mom["decisions"][0]["consensus_assessment"]
    assert len(mom["action_items"]) >= 1
    assert "clarity_score" in mom["action_items"][0]

    # Edit via PUT and verify exported PDF & DOCX contain edited title/next meeting
    mom["next_meeting_date"] = "2026-12-20 10:00 UTC"
    put_resp = await client.put(
        f"/meetings/{meeting_id}/minutes", headers=headers, json=mom
    )
    assert put_resp.status_code == 200
    assert put_resp.json()["content"]["next_meeting_date"] == "2026-12-20 10:00 UTC"

    json_resp = await client.get(
        f"/meetings/{meeting_id}/minutes?format=json", headers=headers
    )
    assert json_resp.status_code == 200
    assert json_resp.json()["content"]["next_meeting_date"] == "2026-12-20 10:00 UTC"

    pdf_resp = await client.get(
        f"/meetings/{meeting_id}/minutes?format=pdf", headers=headers
    )
    assert pdf_resp.status_code == 200
    assert pdf_resp.headers["content-type"].startswith("application/pdf")
    assert pdf_resp.content.startswith(b"%PDF-")

    docx_resp = await client.get(
        f"/meetings/{meeting_id}/minutes?format=docx", headers=headers
    )
    assert docx_resp.status_code == 200
    parsed_doc = Document(BytesIO(docx_resp.content))
    full_text = "\n".join(p.text for p in parsed_doc.paragraphs)
    assert "Minutes of Meeting: Portal Audio Sync" in full_text
    assert "2026-12-20 10:00 UTC" in full_text


@pytest.mark.asyncio
async def test_minutes_error_handling(client: AsyncClient):
    reg = await client.post(
        "/auth/register",
        json={
            "email": "momerr@verimeet.ai",
            "full_name": "Err User",
            "password": "password123",
            "role": "Member",
        },
    )
    headers = {"Authorization": f"Bearer {reg.json()['access_token']}"}

    assert (await client.post("/meetings/9999/minutes/generate", headers=headers)).status_code == 404
    assert (await client.get("/meetings/9999/minutes?format=json", headers=headers)).status_code == 404
    assert (await client.get("/meetings/1/minutes?format=html", headers=headers)).status_code == 422
