from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import get_settings
from app.core.database import init_db
from app.routers import (
    action_items,
    auth,
    commitments,
    dashboard,
    decisions,
    demo,
    evaluation,
    meetings,
    minutes,
    search,
    tasks,
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    yield


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title="VeriMeet: Consensus- and Commitment-Integrity Engine",
        description="Evidence-grounded meeting intelligence auditing evidence, consensus, commitments, drift, and follow-through.",
        version="1.0.0",
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins_list + ["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.include_router(auth.router)
    app.include_router(meetings.router)
    app.include_router(minutes.router)
    app.include_router(commitments.router)
    app.include_router(action_items.router)
    app.include_router(decisions.router)
    app.include_router(tasks.router)
    app.include_router(search.router)
    app.include_router(dashboard.router)
    app.include_router(demo.router)
    app.include_router(evaluation.router)

    @app.get("/health", tags=["health"])
    async def health():
        return {"status": "ok", "app": settings.APP_NAME}

    return app


app = create_app()
