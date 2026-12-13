# VeriMeet

Evidence-grounded meeting intelligence engine that verifies consensus, tracks commitment follow-through across meeting series, and turns confirmed actions into tasks.

## Features
- **Audio & Transcript Ingestion**: Upload MP3/WAV/M4A/MP4 (FFmpeg + Whisper) or TXT/VTT/SRT/DOCX transcripts.
- **Consensus Integrity Analysis**: Stance-tags discussion windows (`PROPOSE`, `AGREE`, `OBJECT`, `QUESTION`, `DEFER`), tracks objection resolution, and flags `FALSE_CONSENSUS` / `CONTESTED` decisions.
- **Commitment Follow-Through Tracker**: Extracts structured commitments (`{task, owner, deadline, deliverable, source_timestamp, source_quote}`), computes a **Clarity Score (0–100)** (`clamp(0, 100, owner(25) + deadline(25) + concrete_deliverable(20|5) + llm_specificity(0..30) - vagueness_penalty(15))`), flags vague items with rewrites, and matches open commitments across meetings in a series via `sentence-transformers` cosine similarity + LLM confirmation (`Done`, `Discussed`, `Dropped`, `Silently Ignored`).
- **Evidence Grounding & Drift/Zombie Detection**: Fuzzy span verification ("Click-to-Proof"), cross-meeting decision drift/reversal timeline, and recurring zombie task escalation.
- **Minutes of Meeting (MoM)**: Generates strict transcript-grounded MoM JSON (attendees, timestamped agenda, Consensus Integrity decisions, Commitment Tracker action items, open issues, next date) with preview/edit UI and PDF/DOCX export.
- **Review Gate, Kanban & Export**: Confirm/edit/reject items before task creation, manage Kanban/list tasks, search meetings, and export Markdown/PDF reports.

## Tech Stack
- **Backend**: Python 3.11+, FastAPI, Pydantic v2, async SQLAlchemy, PostgreSQL + pgvector (SQLite fallback for local dev), Alembic, PyJWT
- **AI / Media**: Gemini / OpenAI LLM interface, `faster-whisper` / OpenAI Whisper STT, `sentence-transformers` (`all-MiniLM-L6-v2`), FFmpeg
- **Frontend**: React 18, TypeScript, Vite, Tailwind CSS, TanStack React Query, Framer Motion, Recharts

## Architecture
```
React (Vite) ──▶ FastAPI Routers ──▶ Services (Extraction, Consensus, Clarity, Follow-Up)
                     │                    │
                     ▼                    ▼
              BackgroundTasks      LLMProvider / STTProvider / SentenceTransformer
                     │                    │
                     └──────▶ PostgreSQL + pgvector (or SQLite) ◀──────┘
```

## Setup
1. **Environment**: Copy `.env.example` to `.env` and set `SECRET_KEY`, `DATABASE_URL`, and optional `GEMINI_API_KEY` or `OPENAI_API_KEY` (defaults to deterministic mock mode when omitted).
2. **Backend**:
   ```bash
   cd backend && python -m venv .venv && .venv\Scripts\activate
   pip install -r requirements.txt
   python -m scripts.seed
   uvicorn app.main:app --reload --port 8000
   ```
3. **Frontend**:
   ```bash
   cd frontend && npm install && npm run dev
   ```
   Or run the full stack via `docker-compose up --build`.

## Usage
1. Sign in at `http://localhost:5173/login` (`admin@verimeet.ai` / `verimeet123`) or test the public demo at `/#try-it-now`.
2. Create or select a **Series** under **Commitments**, then upload a meeting recording or transcript linked to that series.
3. Review extracted decisions, clarity scores, vague commitment rewrites, and consensus badges in **Meeting Detail** and **Review**.
4. Open the **Commitments** tab for the series to inspect `% Done` follow-through rate, evidence snippets, and real-vs-followed-through decisions.
5. Open **Minutes (MoM)** from any meeting to preview, edit, and export formal Minutes of Meeting as PDF or DOCX.

## API Endpoints
| Method | Path | Purpose |
|---|---|---|
| `POST` | `/meetings/upload` | Upload audio/transcript (optional `series_id`) |
| `POST` | `/meetings/{id}/commitments/extract` | Extract commitments & compute clarity scores |
| `GET` | `/series/{id}/commitments` | List series commitments, `% Done`, & decision follow-through |
| `POST` | `/meetings/{id}/followup-check` | Match meeting transcript vs open series commitments |
| `POST` | `/meetings/{id}/minutes/generate` | Generate structured Minutes of Meeting JSON from transcript |
| `GET` | `/meetings/{id}/minutes?format=json\|pdf\|docx` | Preview or download Minutes of Meeting (JSON/PDF/DOCX) |
| `GET` | `/decisions/{id}/consensus` | Inspect stance tags & objection resolutions |
| `GET` | `/decisions/drift` | Cross-meeting `REVERSAL`, `DRIFT`, and `REPEAT` flags |
| `GET` | `/dashboard/overview` | Meeting effectiveness metrics & zombie tasks |
| `POST` | `/demo/audit` | Public no-login transcript audit |

## Project Structure
```
verimeet/
├── backend/app/          # routers, services, models, schemas, providers, workers
├── backend/alembic/      # database migrations
├── backend/scripts/      # seed.py & run_evaluation.py
├── backend/tests/        # pytest unit & integration tests
├── frontend/src/         # React pages, components, API client
├── prompts/              # versioned LLM prompt templates
├── config/               # consensus_weights.yaml
└── data/annotations/     # evaluation datasets
```

## Future Work
- Celery + Redis worker queue for concurrent long-audio transcription.
- Calendar & Slack/Linear webhook integrations for automated follow-up reminders.
- Speaker diarization (`pyannote.audio`) for multi-speaker audio uploads.
