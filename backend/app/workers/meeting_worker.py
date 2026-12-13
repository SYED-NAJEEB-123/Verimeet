from pathlib import Path
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.database import AsyncSessionLocal
from app.models.action_item import ActionItem
from app.models.consensus import Objection, StanceTag
from app.models.decision import Decision
from app.models.meeting import Meeting
from app.models.summary import Summary
from app.models.transcript import TranscriptSegment
from app.providers.factory import get_llm_provider, get_stt_provider
from app.repositories.meeting_repo import MeetingRepository
from app.services.audio_service import AudioService
from app.services.commitment_service import CommitmentService
from app.services.commitment_tracker_service import CommitmentTrackerService
from app.services.consensus_service import ConsensusService
from app.services.drift_service import DriftService
from app.services.extraction_service import ExtractionService
from app.services.grounding_service import GroundingService
from app.services.minutes_service import MinutesService
from app.services.transcript_parser import ParsedSegment, TranscriptParserService
from app.services.zombie_service import ZombieService


async def process_meeting_job(meeting_id: int) -> None:
    """Entry point invoked by FastAPI BackgroundTasks."""
    async with AsyncSessionLocal() as db:
        await process_meeting_pipeline(db, meeting_id)


async def process_meeting_pipeline(db: AsyncSession, meeting_id: int) -> Meeting | None:
    repo = MeetingRepository()
    meeting = await repo.get_by_id(db, meeting_id)
    if not meeting:
        return None

    try:
        meeting.status = "transcribing"
        meeting.progress = 10
        meeting.status_message = "Preparing media or transcript"
        await db.commit()

        parsed_segments: list[ParsedSegment] = []
        file_path = Path(meeting.file_path) if meeting.file_path else None

        if meeting.source_type == "audio":
            audio_svc = AudioService()
            stt_provider = get_stt_provider()
            work_dir = Path(get_settings().UPLOAD_DIR) / f"meeting_{meeting.id}_chunks"
            chunks, duration = await audio_svc.prepare_audio_chunks(file_path, work_dir)
            meeting.duration_seconds = duration
            meeting.progress = 25
            meeting.status_message = "Running speech-to-text transcription"
            await db.commit()

            stt_segments = await stt_provider.transcribe(
                chunks, chunk_offset_seconds=float(get_settings().AUDIO_CHUNK_SECONDS)
            )
            parsed_segments = [
                ParsedSegment(
                    segment_index=s.segment_index,
                    speaker=s.speaker,
                    start_time=s.start_time,
                    end_time=s.end_time,
                    text=s.text,
                )
                for s in stt_segments
            ]
        else:
            parser = TranscriptParserService()
            if file_path and file_path.exists():
                parsed_segments = parser.parse_file(file_path)
            if parsed_segments:
                meeting.duration_seconds = max(s.end_time for s in parsed_segments)

        # Clear any prior segments (idempotent re-run)
        meeting.segments.clear()
        await db.flush()

        for seg in parsed_segments:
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

        meeting.status = "analyzing"
        meeting.progress = 55
        meeting.status_message = "Extracting grounded decisions and commitments"
        await db.commit()

        # Reload meeting with persisted segments
        meeting = await repo.get_by_id(db, meeting_id)
        assert meeting is not None

        llm = get_llm_provider()
        extraction = await ExtractionService(llm).extract(meeting.segments)
        talk_share = TranscriptParserService.compute_talk_time_share(parsed_segments)

        if meeting.summary:
            meeting.summary.overview = extraction.summary
            meeting.summary.key_topics = extraction.key_topics
            meeting.summary.talk_time_share = talk_share
        else:
            db.add(
                Summary(
                    meeting_id=meeting.id,
                    overview=extraction.summary,
                    key_topics=extraction.key_topics,
                    talk_time_share=talk_share,
                )
            )

        # Auto-attach topic tags
        if extraction.key_topics:
            existing_names = {t.name.lower() for t in meeting.tags}
            new_tags = await repo.get_or_create_tags(
                db, [t for t in extraction.key_topics[:4] if t.lower() not in existing_names]
            )
            meeting.tags.extend(new_tags)

        meeting.progress = 72
        meeting.status_message = "Verifying evidence spans and analyzing consensus"
        await db.commit()

        grounding_svc = GroundingService()
        consensus_svc = ConsensusService(llm)
        commitment_svc = CommitmentService()

        for dec_in in extraction.decisions:
            g = grounding_svc.verify_quote(
                dec_in.source_quote, meeting.segments, dec_in.segment_index
            )
            c = await consensus_svc.analyze_decision(
                decision_statement=dec_in.statement,
                decision_segment_index=g.matched_segment_index,
                segments=meeting.segments,
                method="verimeet_full",
            )
            emb = await llm.embed(f"{dec_in.topic}: {dec_in.statement}")
            decision = Decision(
                meeting_id=meeting.id,
                topic=dec_in.topic,
                statement=dec_in.statement,
                source_quote=dec_in.source_quote,
                speaker=dec_in.speaker,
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
            )
            db.add(decision)
            await db.flush()

            for st in c.stances:
                db.add(
                    StanceTag(
                        decision_id=decision.id,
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
                        decision_id=decision.id,
                        segment_index=ob["segment_index"],
                        speaker=ob["speaker"],
                        timestamp_start=ob["timestamp_start"],
                        quote=ob["quote"],
                        resolution_status=ob["resolution_status"],
                        resolved_by_segment_index=ob["resolved_by_segment_index"],
                        explanation=ob["explanation"],
                    )
                )

        for ai_in in extraction.action_items:
            g = grounding_svc.verify_quote(
                ai_in.source_quote, meeting.segments, ai_in.segment_index
            )
            commit = commitment_svc.assess(
                task_text=ai_in.task,
                owner=ai_in.owner,
                due_date=ai_in.due_date,
                source_quote=ai_in.source_quote,
                speaker=ai_in.speaker,
                segment_index=g.matched_segment_index,
                segments=meeting.segments,
            )
            emb = await llm.embed(ai_in.task)
            db.add(
                ActionItem(
                    meeting_id=meeting.id,
                    task_text=ai_in.task,
                    owner=ai_in.owner,
                    due_date_text=ai_in.due_date,
                    source_quote=ai_in.source_quote,
                    speaker=ai_in.speaker,
                    segment_index=g.matched_segment_index,
                    timestamp_start=g.timestamp_start,
                    timestamp_end=g.timestamp_end,
                    evidence_span=g.evidence_span,
                    grounding_score=g.grounding_score,
                    possible_hallucination=g.possible_hallucination,
                    commitment_type=commit.commitment_type,
                    confidence=commit.confidence,
                    needs_clarification=commit.needs_clarification,
                    commitment_signals=commit.signals,
                    embedding=emb,
                )
            )

        await db.flush()
        meeting.progress = 88
        meeting.status_message = "Running cross-meeting drift and zombie detectors"
        await db.commit()

        meeting = await repo.get_by_id(db, meeting_id)
        assert meeting is not None
        await DriftService(llm).evaluate_meeting_decisions(db, meeting)
        await ZombieService().detect_zombies_for_meeting(db, meeting)

        tracker = CommitmentTrackerService(llm=llm)
        await tracker.extract_commitments(db, meeting)
        if meeting.series_id:
            await tracker.run_followup_check(db, meeting)

        meeting = await repo.get_by_id(db, meeting_id)
        assert meeting is not None
        await MinutesService(llm=llm).generate_minutes(db, meeting)

        meeting.status = "completed"
        meeting.progress = 100
        meeting.status_message = "Audit complete"
        await db.commit()
        return await repo.get_by_id(db, meeting_id)
    except Exception as exc:
        meeting.status = "failed"
        meeting.error_message = str(exc)
        meeting.status_message = "Processing failed"
        await db.commit()
        return meeting
