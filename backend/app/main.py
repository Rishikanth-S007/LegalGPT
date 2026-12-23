import logging
import os
import threading
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from typing import Literal, Optional

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from app.api.endpoints import auth
from app.config.settings import settings
from app.db.base import Base
from app.db.session import engine
from app.init_db import seed_database
from app.models import scholarship as _scholarship_model  # noqa: F401  (registers the table)
from app.models import user as _user_model  # noqa: F401  (registers the table)
from app.routers import google_auth
from app.services import law_engine, llm_service
from app.services.scholarship_service import scholarship_service

log = logging.getLogger("legalgpt")

Base.metadata.create_all(bind=engine)


def _warm_model() -> None:
    if os.getenv("SEMANTIC", "1") == "0":  # escape hatch if the host runs out of memory
        log.warning("SEMANTIC=0: semantic fallback disabled, keyword routing only")
        return
    try:
        law_engine.load_model()
        log.info("semantic model ready")
    except Exception:
        log.exception("semantic model failed to load; keyword routing still works")


@asynccontextmanager
async def lifespan(app: FastAPI):
    try:
        law_engine.load_kb()
    except Exception:
        log.exception("knowledge base failed to load (did you run scripts/build_kb.py?)")
    try:
        seed_database()  # scholarships live in SQLite; free hosts wipe it on every restart
    except Exception:
        log.exception("scholarship seeding failed")
    threading.Thread(target=_warm_model, daemon=True, name="model-warmup").start()
    yield


app = FastAPI(title=settings.app_name, version="3.0.0", lifespan=lifespan)

# No cookies are used (the JWT travels in a header), so credentials stay off.
app.add_middleware(
    CORSMiddleware,
    allow_origins=[o.strip() for o in settings.cors_origins.split(",") if o.strip()],
    allow_origin_regex=(
        r"^https://legal-gpt[a-z0-9-]*\.vercel\.app$"
        r"|^https://rishikanth-s\.vercel\.app$"
        r"|^http://localhost:\d+$"
    ),
    allow_credentials=False,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["Content-Type", "Authorization"],
    max_age=86400,
)

app.include_router(auth.router, prefix="/api/auth", tags=["auth"])
app.include_router(google_auth.router, prefix="/api/auth", tags=["auth"])


class QueryRequest(BaseModel):
    query: str = Field(min_length=3, max_length=1000)
    language: Literal["en", "hi"] = "en"


class ScholarshipQuery(BaseModel):
    query: str = Field(min_length=1, max_length=200)
    language: str = "en"
    filters: Optional[dict] = None


@app.get("/")
def root():
    return {"service": "LegalGPT API", "version": "3.0.0", "docs": "/docs"}


@app.get("/health")
def health():
    """Always 200 so the host's health check passes while the semantic model loads."""
    s = law_engine.status()
    return {"status": "ok" if s["kb_ready"] else "degraded", **s, "llm": llm_service.status(),
            "timestamp": datetime.now(timezone.utc).isoformat()}


@app.post("/api/predict")
def predict(req: QueryRequest, request: Request):
    # Plain `def`: FastAPI runs it in its thread pool, so no per-request executor is needed.
    if not law_engine.status()["kb_ready"]:
        raise HTTPException(status_code=503, detail="Knowledge base is not loaded.")
    try:
        # Behind Render's proxy the client address is the first X-Forwarded-For entry.
        fwd = request.headers.get("x-forwarded-for", "")
        ip = fwd.split(",")[0].strip() or (request.client.host if request.client else "")
        # Hindi input: the embedding model is English-only, so the LLM first restates the situation in
        # English for routing and retrieval. Without it the Devanagari keyword rules take over.
        engine_query, via = llm_service.prepare_query(req.query, ip)
        result = law_engine.predict(engine_query)
        if via:
            result["routed_via"] = via
        return {"response": llm_service.enhance(result, req.query, req.language, ip)}
    except law_engine.EngineWarming:
        raise HTTPException(status_code=503, detail="The semantic model is still warming up. Try again in a few seconds.")


@app.post("/api/scholarship/search")
async def search_scholarships(req: ScholarshipQuery):
    result = await scholarship_service.search_scholarships(req.query, req.filters, req.language)
    return {**result, "timestamp": datetime.now(timezone.utc).isoformat()}
