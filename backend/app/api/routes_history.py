from __future__ import annotations

import csv
import io
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app.database import crud
from app.database.database import get_db
from app.schemas.analysis import HistoryItem, HistoryPage
from app.services.report_pdf import build_pdf

router = APIRouter(prefix="/api/history", tags=["history"])


def _csv_safe(value) -> str:
    """Prevent CSV/formula injection when opened in Excel."""
    s = "" if value is None else str(value)
    return "'" + s if s[:1] in ("=", "+", "-", "@", "\t", "\r") else s


@router.get("", response_model=HistoryPage, summary="List analysed postings")
def list_history(
    search: str = Query("", max_length=200, description="Search company or job title"),
    risk_level: str = Query("", pattern="^(|LOW|MEDIUM|HIGH|low|medium|high)$"),
    sort: str = Query("desc", pattern="^(desc|asc|risk_desc|risk_asc)$"),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
) -> HistoryPage:
    rows, total = crud.list_history(db, search, risk_level, sort, page, page_size)
    items = [HistoryItem.model_validate(a).model_copy(update={"indicator_count": n}) for a, n in rows]
    return HistoryPage(items=items, total=total, page=page, page_size=page_size)


@router.get("/export/csv", summary="Export history as CSV")
def export_csv(
    search: str = Query("", max_length=200),
    risk_level: str = Query("", pattern="^(|LOW|MEDIUM|HIGH|low|medium|high)$"),
    db: Session = Depends(get_db),
):
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(["id", "analysed_at_utc", "scan_type", "job_title", "company_name", "risk_score", "risk_level",
                "ml_probability", "model_prediction", "indicator_count", "indicator_ids", "indicators",
                "recruiter_email_masked", "model_version"])
    for a in crud.all_for_export(db, search, risk_level):
        w.writerow([_csv_safe(x) for x in [
            a.id, a.created_at.isoformat(timespec="seconds"), a.scan_type, a.job_title, a.company_name,
            a.risk_score, a.risk_level, a.ml_probability, a.prediction, len(a.indicators),
            " ".join(i.rule_id for i in a.indicators), "; ".join(i.rule_name for i in a.indicators),
            a.recruiter_email_masked, a.model_version,
        ]])
    filename = f"scamshield_history_{datetime.now():%Y%m%d_%H%M}.csv"
    return StreamingResponse(iter([buf.getvalue()]), media_type="text/csv",
                             headers={"Content-Disposition": f'attachment; filename="{filename}"'})


@router.get("/{analysis_id}", summary="Get one full analysis report")
def get_history_item(analysis_id: int, db: Session = Depends(get_db)) -> dict:
    a = crud.get_analysis(db, analysis_id)
    if a is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Analysis not found")
    report = dict(a.report.report_json) if a.report else {}
    report.update({
        "id": a.id, "created_at": a.created_at.isoformat(), "scan_type": a.scan_type,
        "input": {
            "company_website": a.company_website, "recruiter_name": a.recruiter_name,
            "recruiter_email_masked": a.recruiter_email_masked, "recruiter_phone_masked": a.recruiter_phone_masked,
            "salary_offered": a.salary_offered, "job_location": a.job_location, "employment_type": a.employment_type,
            "experience_required": a.experience_required, "application_fee": a.application_fee,
            "application_url": a.application_url, "job_text_redacted": a.job_text_redacted,
        },
    })
    return report


@router.get("/{analysis_id}/pdf", summary="Download a PDF report", response_class=Response)
def get_pdf(analysis_id: int, db: Session = Depends(get_db)) -> Response:
    a = crud.get_analysis(db, analysis_id)
    if a is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Analysis not found")
    pdf = build_pdf(a, a.report.report_json if a.report else {})
    return Response(content=pdf, media_type="application/pdf",
                    headers={"Content-Disposition": f'attachment; filename="scamshield_report_{a.id}.pdf"'})


@router.delete("/{analysis_id}", status_code=status.HTTP_204_NO_CONTENT, summary="Delete an analysis")
def delete_history_item(analysis_id: int, db: Session = Depends(get_db)) -> Response:
    if not crud.delete_analysis(db, analysis_id):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Analysis not found")
    return Response(status_code=status.HTTP_204_NO_CONTENT)
