"""ScamShield AI - FastAPI application entry point.

Run (from backend/):  uvicorn app.main:app --reload --port 8000
Docs:                 http://localhost:8000/docs
"""
from __future__ import annotations

import logging
import os
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api import routes_analysis, routes_history, routes_misc, routes_scamtrail
from app.core.config import get_settings
from app.core.logging_config import setup_logging
from app.database.database import init_db
from app.ml.predict import get_model

settings = get_settings()
setup_logging(settings.log_level)
log = logging.getLogger("scamshield")
MAX_BODY_BYTES = int(settings.max_upload_mb * 1024 * 1024) + 64 * 1024


@asynccontextmanager
async def lifespan(_: FastAPI):
    get_model()  # load the ML model once
    init_db()
    log.info("ScamShield AI ready (model loaded: %s)", get_model().available)
    yield


app = FastAPI(
    title="ScamShield AI API",
    version=settings.app_version,
    description=(
        "Intelligent detection of fraudulent job & internship postings. Hybrid of a TF-IDF + Logistic "
        "Regression model trained on the public EMSCAD dataset and a configurable India-specific rule engine. "
        "Risk scores are estimates, not proof of fraud."
    ),
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=False,
    allow_methods=["GET", "POST", "DELETE", "OPTIONS"],
    allow_headers=["*"],
    expose_headers=["Content-Disposition"],
)


@app.middleware("http")
async def limit_body_size(request: Request, call_next):
    length = request.headers.get("content-length")
    if length and length.isdigit() and int(length) > MAX_BODY_BYTES:
        return JSONResponse(status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                            content={"detail": "Request body too large"})
    return await call_next(request)


PUBLIC_DEMO = os.getenv("PUBLIC_DEMO") == "1"
_PUBLIC_BLOCKED_WRITES = ("/api/demo/load",)  # visitors' analyses are never stored (analyzer.analyze_posting)


@app.middleware("http")
async def public_demo_guard(request: Request, call_next):
    """Public demo (PUBLIC_DEMO=1): no deletes, no bulk demo writes; analyses are not persisted, so read-only pages
    only ever show data created locally by the operator."""
    if PUBLIC_DEMO and (request.method == "DELETE" or request.url.path.startswith(_PUBLIC_BLOCKED_WRITES)):
        return JSONResponse(status_code=status.HTTP_403_FORBIDDEN, content={"detail": "Disabled in the public demo"})
    return await call_next(request)


@app.exception_handler(RequestValidationError)
async def validation_handler(_: Request, exc: RequestValidationError):
    errors = []
    for e in exc.errors():
        loc = ".".join(str(x) for x in e.get("loc", []) if x not in ("body", "query"))
        msg = str(e.get("msg", "")).replace("Value error, ", "")
        errors.append({"field": loc, "message": msg})
    summary = "; ".join(f"{x['field']}: {x['message']}" if x["field"] else x["message"] for x in errors)
    return JSONResponse(status_code=422,
                        content={"detail": summary or "Invalid input", "errors": errors})


@app.exception_handler(Exception)
async def unhandled_handler(_: Request, exc: Exception):
    log.exception("Unhandled error: %s", exc)
    return JSONResponse(status_code=500, content={"detail": "Internal server error. Check backend logs."})


app.include_router(routes_analysis.router)
app.include_router(routes_history.router)
app.include_router(routes_misc.router)
app.include_router(routes_scamtrail.router)


@app.get("/", include_in_schema=False)
def root():
    static = os.getenv("SERVE_STATIC_DIR")
    if static and os.path.isfile(os.path.join(static, "index.html")):
        from fastapi.responses import FileResponse
        return FileResponse(os.path.join(static, "index.html"))
    return {"app": settings.app_name, "docs": "/docs", "health": "/api/health"}


# Single-container hosting (e.g. Hugging Face Space): serve the built UI from this app when SERVE_STATIC_DIR is set.
_STATIC = os.getenv("SERVE_STATIC_DIR")
if _STATIC and os.path.isdir(_STATIC):
    from fastapi.responses import FileResponse
    from fastapi.staticfiles import StaticFiles

    app.mount("/assets", StaticFiles(directory=os.path.join(_STATIC, "assets")), name="assets")

    @app.get("/{path:path}", include_in_schema=False)
    def spa(path: str):
        if path.startswith("api/"):
            return JSONResponse(status_code=404, content={"detail": "Not Found"})
        f = os.path.join(_STATIC, path)
        if path and os.path.isfile(f) and os.path.realpath(f).startswith(os.path.realpath(_STATIC)):
            return FileResponse(f)
        return FileResponse(os.path.join(_STATIC, "index.html"))

