from __future__ import annotations

import csv
import io
import logging
from collections import Counter

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from pydantic import ValidationError
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.database.database import get_db
from app.schemas.analysis import AnalysisResult, AnalyzeRequest, BulkResponse, BulkResultRow
from app.services.analyzer import analyze_posting

router = APIRouter(prefix="/api", tags=["analysis"])
log = logging.getLogger(__name__)

TEXT_ALIASES = ("job_description", "description", "job_text", "text", "posting", "job_posting", "content")
FIELD_ALIASES = {
    "job_title": ("job_title", "title", "position", "role"),
    "company_name": ("company_name", "company", "employer"),
    "company_website": ("company_website", "website"),
    "recruiter_name": ("recruiter_name",),
    "recruiter_email": ("recruiter_email", "email"),
    "recruiter_phone": ("recruiter_phone", "phone"),
    "salary_offered": ("salary_offered", "salary", "salary_range", "stipend"),
    "job_location": ("job_location", "location"),
    "employment_type": ("employment_type",),
    "experience_required": ("experience_required", "experience", "required_experience"),
    "application_fee": ("application_fee", "fee"),
    "interview_process": ("interview_process",),
    "application_url": ("application_url", "apply_url", "url"),
    "additional_requirements": ("additional_requirements", "requirements"),
}


@router.post("/analyze", response_model=AnalysisResult, status_code=status.HTTP_201_CREATED,
             summary="Analyse one job / internship posting")
def analyze(req: AnalyzeRequest, db: Session = Depends(get_db)) -> AnalysisResult:
    result = analyze_posting(req, db)
    log.info("Analysis %s: score=%s level=%s", result.id, result.risk_score, result.risk_level)
    return result


def _decode(raw: bytes) -> str:
    for enc in ("utf-8-sig", "cp1252", "latin-1"):
        try:
            return raw.decode(enc)
        except UnicodeDecodeError:
            continue
    raise HTTPException(status.HTTP_400_BAD_REQUEST, "Could not decode the CSV file (use UTF-8).")


def _row_to_request(row: dict) -> AnalyzeRequest:
    low = {(k or "").strip().lower(): (v or "").strip() for k, v in row.items() if k}
    text = next((low[a] for a in TEXT_ALIASES if low.get(a)), "")
    fields = {}
    for target, aliases in FIELD_ALIASES.items():
        val = next((low[a] for a in aliases if low.get(a)), "")
        if val:
            fields[target] = val
    if fields.get("job_title") and len(text) >= 20:
        return AnalyzeRequest(scan_type="detailed", job_text=text, **fields)
    combined = "\n".join(x for x in [fields.get("job_title", ""), text] if x)
    return AnalyzeRequest(scan_type="quick", job_text=combined, **{k: v for k, v in fields.items() if k != "job_title"})


@router.post("/analyze/bulk", response_model=BulkResponse, summary="Bulk-analyse job postings from a CSV file")
async def analyze_bulk(file: UploadFile = File(...), db: Session = Depends(get_db)) -> BulkResponse:
    s = get_settings()
    name = file.filename or "upload.csv"
    if not name.lower().endswith(".csv"):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Only .csv files are accepted.")
    if file.content_type and file.content_type not in (
        "text/csv", "application/vnd.ms-excel", "application/csv", "text/plain", "application/octet-stream",
    ):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, f"Unsupported content type {file.content_type}.")
    limit = int(s.max_upload_mb * 1024 * 1024)
    raw = await file.read(limit + 1)
    if len(raw) > limit:
        raise HTTPException(status.HTTP_413_REQUEST_ENTITY_TOO_LARGE, f"File exceeds {s.max_upload_mb} MB limit.")
    if not raw.strip():
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "The CSV file is empty.")

    text = _decode(raw)
    if "\x00" in text:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "File looks binary, not CSV.")
    reader = csv.DictReader(io.StringIO(text))
    headers = [h.strip().lower() for h in (reader.fieldnames or []) if h]
    if not any(h in TEXT_ALIASES for h in headers):
        raise HTTPException(status.HTTP_400_BAD_REQUEST,
                            f"CSV needs a text column named one of: {', '.join(TEXT_ALIASES)}.")

    results: list[BulkResultRow] = []
    counts: Counter = Counter()
    for i, row in enumerate(reader, start=1):
        if i > s.max_bulk_rows:
            results.append(BulkResultRow(row=i, error=f"Row limit of {s.max_bulk_rows} reached; remaining rows skipped."))
            break
        try:
            req = _row_to_request(row)
            res = analyze_posting(req, db, scan_type="bulk")
            counts[res.risk_level] += 1
            results.append(BulkResultRow(row=i, id=res.id, job_title=res.job_title, company_name=res.company_name,
                                         risk_score=res.risk_score, risk_level=res.risk_level,
                                         ml_probability=res.ml_probability, indicator_count=len(res.detected_indicators)))
        except ValidationError as exc:
            msg = "; ".join(e["msg"].replace("Value error, ", "") for e in exc.errors())
            results.append(BulkResultRow(row=i, error=msg))
        except Exception as exc:  # keep processing other rows
            log.exception("Bulk row %s failed", i)
            results.append(BulkResultRow(row=i, error=f"Analysis failed: {exc}"))

    analyzed = sum(1 for r in results if r.error is None)
    return BulkResponse(filename=name, total_rows=len(results), analyzed=analyzed, failed=len(results) - analyzed,
                        summary={"LOW": counts["LOW"], "MEDIUM": counts["MEDIUM"], "HIGH": counts["HIGH"]},
                        results=results)
