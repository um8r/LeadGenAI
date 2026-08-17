"""FastAPI application entrypoint."""
import logging

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from backend.api import analytics, campaigns, leads
from backend.config import get_settings
from backend.database import init_db

logger = logging.getLogger("leadgenai")

app = FastAPI(
    title="LeadGenAI",
    description="AI-Powered B2B Lead Generation & Intelligent Outreach Automation",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(campaigns.router)
app.include_router(leads.router)
app.include_router(analytics.router)


@app.on_event("startup")
def on_startup() -> None:
    init_db()
    settings = get_settings()
    logger.info("LeadGenAI backend started. Demo mode: %s. Claude configured: %s",
                settings.demo_mode, settings.claude_configured)


@app.get("/")
def root():
    settings = get_settings()
    return {
        "app": "LeadGenAI",
        "status": "running",
        "demo_mode": settings.demo_mode,
        "claude_configured": settings.claude_configured,
    }


@app.get("/health")
def health():
    return {"status": "ok"}


@app.exception_handler(Exception)
async def unhandled_exception_handler(request, exc):  # pragma: no cover
    logger.error("Unhandled exception on %s: %s", request.url.path, exc)
    return JSONResponse(status_code=500, content={"detail": "Internal server error."})
