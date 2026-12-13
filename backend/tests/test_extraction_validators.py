import json
import pytest
from pydantic import ValidationError
from app.providers.mock_llm_provider import MockLLMProvider
from app.schemas.extraction import ExtractionPayload


def test_extraction_payload_rejects_missing_fields():
    bad = {"summary": "Short", "key_topics": []}
    with pytest.raises(ValidationError):
        ExtractionPayload.model_validate(bad)


def test_extraction_payload_validates_timestamps():
    good = {
        "summary": "Team aligned on shipping Q3 telemetry.",
        "key_topics": ["Telemetry"],
        "decisions": [
            {
                "topic": "Telemetry",
                "statement": "Enable OpenTelemetry tracing in staging.",
                "source_quote": "Let's enable OpenTelemetry tracing in staging.",
                "speaker": "Elena",
                "segment_index": 1,
                "timestamp_start": 12.5,
                "timestamp_end": 10.0,  # validator clamps >= timestamp_start
            }
        ],
        "action_items": [],
    }
    parsed = ExtractionPayload.model_validate(good)
    assert parsed.decisions[0].timestamp_end == 12.5


@pytest.mark.asyncio
async def test_mock_llm_extraction_returns_valid_schema():
    llm = MockLLMProvider()
    prompt = (
        "Transcript:\n"
        "[0] 0.0s-8.0s Maya: Let's launch the customer portal on Friday.\n"
        "[1] 8.0s-16.0s Priya: I'll update the release checklist by Thursday.\n"
    )
    res = await llm.generate_json(prompt, ExtractionPayload)
    assert len(res.decisions) >= 1
    assert len(res.action_items) >= 1
    assert res.action_items[0].owner == "Priya"
