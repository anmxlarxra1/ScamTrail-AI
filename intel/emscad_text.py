"""Canonical EMSCAD posting text (identical input for systems A, B and C)."""
FIELDS = ["title", "location", "department", "salary_range", "company_profile", "description",
          "requirements", "benefits", "employment_type", "required_experience", "required_education",
          "industry", "function"]


def posting_text(r: dict) -> str:
    parts = []
    for f in FIELDS:
        v = (r.get(f) or "").strip()
        if v:
            parts.append(f"{f.replace('_', ' ').title()}: {v}")
    return "\n".join(parts)
