"""Generate a PDF report for one analysis (ReportLab). Recruiter details appear masked only."""
from __future__ import annotations

import io
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

LEVEL_COLORS = {"LOW": colors.HexColor("#10b981"), "MEDIUM": colors.HexColor("#f59e0b"), "HIGH": colors.HexColor("#ef4444")}
NAVY = colors.HexColor("#0b1120")
PURPLE = colors.HexColor("#7c3aed")


def _t(value) -> str:
    """Escape for ReportLab paragraphs; built-in fonts have no rupee glyph."""
    return escape(str(value if value is not None else "")).replace("₹", "Rs. ")


def build_pdf(analysis, report: dict) -> bytes:
    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4, leftMargin=18 * mm, rightMargin=18 * mm,
                            topMargin=16 * mm, bottomMargin=16 * mm,
                            title=f"ScamShield AI Report #{analysis.id}", author="ScamShield AI")
    ss = getSampleStyleSheet()
    h1 = ParagraphStyle("h1", parent=ss["Title"], textColor=NAVY, fontSize=20, spaceAfter=4)
    h2 = ParagraphStyle("h2", parent=ss["Heading2"], textColor=PURPLE, fontSize=12.5, spaceBefore=10, spaceAfter=4)
    body = ParagraphStyle("b", parent=ss["BodyText"], fontSize=9.5, leading=13)
    small = ParagraphStyle("s", parent=body, fontSize=8, leading=10.5, textColor=colors.HexColor("#475569"))
    center = ParagraphStyle("c", parent=body, alignment=TA_CENTER)
    big = ParagraphStyle("big", parent=center, leading=30)
    level = report.get("risk_level", analysis.risk_level)
    lc = LEVEL_COLORS.get(level, colors.grey)

    el = [Paragraph("ScamShield AI: Job Fraud Risk Report", h1),
          Paragraph(_t(f"Report #{analysis.id}  |  Generated from analysis on {analysis.created_at:%d %b %Y, %H:%M} UTC  |  "
                       f"{analysis.scan_type.title()} scan"), small), Spacer(1, 8)]

    score_tbl = Table(
        [[Paragraph(f"<font size=26 color='{lc.hexval()}'><b>{analysis.risk_score}</b></font><font size=10>/100</font>", big),
          Paragraph(f"<font size=15 color='{lc.hexval()}'><b>{level} RISK</b></font>", ParagraphStyle("lv", parent=center, leading=18)),
          Paragraph(_t(f"Model fraud probability: {analysis.ml_probability:.1%}") if analysis.ml_probability is not None
                    else "Model not available (rules only)", center),
          Paragraph(_t(f"Model prediction: {analysis.prediction}"), center)]],
        colWidths=[38 * mm, 42 * mm, 48 * mm, 46 * mm],
    )
    score_tbl.setStyle(TableStyle([
        ("BOX", (0, 0), (-1, -1), 1, lc), ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#f8fafc")),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("TOPPADDING", (0, 0), (-1, -1), 8), ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
    ]))
    el += [score_tbl, Spacer(1, 6)]

    details = [
        ("Job title", analysis.job_title or "-"), ("Company", analysis.company_name or "-"),
        ("Company website", analysis.company_website or "-"), ("Location", analysis.job_location or "-"),
        ("Salary offered", analysis.salary_offered or "-"), ("Employment type", analysis.employment_type or "-"),
        ("Recruiter email (masked)", analysis.recruiter_email_masked or "-"),
        ("Recruiter phone (masked)", analysis.recruiter_phone_masked or "-"),
        ("Model version", analysis.model_version or "-"),
    ]
    dt = Table([[Paragraph(f"<b>{_t(k)}</b>", body), Paragraph(_t(v), body)] for k, v in details], colWidths=[48 * mm, 126 * mm])
    dt.setStyle(TableStyle([("GRID", (0, 0), (-1, -1), 0.3, colors.HexColor("#cbd5e1")),
                            ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#f1f5f9")), ("VALIGN", (0, 0), (-1, -1), "TOP")]))
    el += [Paragraph("Posting details", h2), dt]

    bd = report.get("score_breakdown", {})
    if bd:
        comp = ", ".join(f"{k}: {v}" for k, v in bd.get("category_components", {}).items()) or "none"
        el += [Paragraph("How the score was calculated", h2),
               Paragraph(_t(bd.get("formula", "")), small),
               Paragraph(_t(f"ML weight = {bd.get('ml_weight')}; ML component = {bd.get('ml_component')}; "
                            f"rule categories (strongest weight x100) = {comp}; combined = {bd.get('combined_score')}"), body)]

    inds = report.get("detected_indicators", [])
    el.append(Paragraph(f"Detected warning signs ({len(inds)})", h2))
    if inds:
        rows = [[Paragraph(f"<b>{h}</b>", small) for h in ("Rule", "Severity", "Matched text", "Why it matters")]]
        for i in inds:
            rows.append([Paragraph(_t(f"{i['rule_id']}: {i['rule_name']}"), small), Paragraph(_t(i["severity"]), small),
                         Paragraph(_t(i.get("matched_text", "")), small), Paragraph(_t(i.get("explanation", "")), small)])
        it = Table(rows, colWidths=[36 * mm, 18 * mm, 52 * mm, 68 * mm], repeatRows=1)
        it.setStyle(TableStyle([("GRID", (0, 0), (-1, -1), 0.3, colors.HexColor("#cbd5e1")),
                                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#ede9fe")), ("VALIGN", (0, 0), (-1, -1), "TOP")]))
        el.append(it)
    else:
        el.append(Paragraph("No rule-based warning signs were detected.", body))

    terms = report.get("ml_fraud_terms", [])
    if terms:
        el += [Paragraph("Words that pushed the AI model towards 'fraudulent'", h2),
               Paragraph(_t(", ".join(t["term"] for t in terms)), body)]

    cred = report.get("company_credibility", [])
    if cred:
        el.append(Paragraph("Company credibility signals (informational)", h2))
        for c in cred:
            mark = "+" if c.get("positive") else "-"
            el.append(Paragraph(_t(f"[{mark}] {c['signal']}: {c['detail']}"), body))

    el.append(Paragraph("Recommendations", h2))
    for r in report.get("recommendations", []):
        el.append(Paragraph(_t("• " + r), body))

    el += [Paragraph("Important notes", h2), Paragraph(_t(report.get("evidence_note", "")), small), Spacer(1, 3),
           Paragraph(_t(report.get("disclaimer", "")), small)]

    doc.build(el)
    return buf.getvalue()
