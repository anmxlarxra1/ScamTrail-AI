"""Data loading, cleaning and text normalisation for the fraud classifier.

Supported CSV formats
---------------------
1. EMSCAD / Kaggle "Real or Fake Job Posting" format (fake_job_postings.csv) with columns
   title, company_profile, description, requirements, benefits, ..., fraudulent.
2. A generic format with a `text` column and a `label` column. Labels may be
   1/0, true/false, fraud/genuine, fraudulent/real, fake/real.

The same `normalize_text` function is used at training time and at prediction time,
so the model always sees identically processed text.
"""
from __future__ import annotations

import html
import re
from pathlib import Path

import pandas as pd

EMSCAD_TEXT_FIELDS = [
    "title",
    "location",
    "department",
    "salary_range",
    "company_profile",
    "description",
    "requirements",
    "benefits",
    "employment_type",
    "required_experience",
    "required_education",
    "industry",
    "function",
]

_LABEL_MAP = {
    "1": 1, "true": 1, "fraud": 1, "fraudulent": 1, "fake": 1, "scam": 1, "yes": 1,
    "0": 0, "false": 0, "genuine": 0, "real": 0, "legit": 0, "legitimate": 0, "no": 0,
}

_TAG_RE = re.compile(r"<[^>]+>")
_EMSCAD_PLACEHOLDER_RE = re.compile(r"#(URL|EMAIL|PHONE)_[^#]*#", re.IGNORECASE)
_URL_RE = re.compile(r"(https?://\S+|www\.\S+)", re.IGNORECASE)
_EMAIL_RE = re.compile(r"\b[\w.+-]+@[\w-]+\.[\w.-]+\b")
_PHONE_RE = re.compile(r"(?:\+?\d[\d\s-]{8,}\d)")
_MONEY_RE = re.compile(r"(?:₹|rs\.?|inr|\$|usd|£|€)\s?\d[\d,]*(?:\.\d+)?", re.IGNORECASE)
_NON_ALNUM_RE = re.compile(r"[^a-z0-9\s]")
_WS_RE = re.compile(r"\s+")
# EMSCAD has many words glued together where HTML list items were removed: "teamWe" -> "team We"
_CAMEL_GLUE_RE = re.compile(r"([a-z])([A-Z])")


def normalize_text(text: str | None) -> str:
    """Lowercase, strip HTML, replace URLs/emails/phones/amounts with tokens, collapse spaces."""
    if text is None or (isinstance(text, float) and pd.isna(text)):
        return ""
    t = html.unescape(str(text))
    t = _TAG_RE.sub(" ", t)
    t = _EMSCAD_PLACEHOLDER_RE.sub(lambda m: f" {m.group(1).lower()}token ", t)
    t = _CAMEL_GLUE_RE.sub(r"\1 \2", t)
    t = _URL_RE.sub(" urltoken ", t)
    t = _EMAIL_RE.sub(" emailtoken ", t)
    t = _MONEY_RE.sub(" moneytoken ", t)
    t = _PHONE_RE.sub(" phonetoken ", t)
    t = t.lower()
    t = _NON_ALNUM_RE.sub(" ", t)
    return _WS_RE.sub(" ", t).strip()


def build_document(fields: dict) -> str:
    """Concatenate the available text fields of one posting into one raw document."""
    parts = []
    for key in EMSCAD_TEXT_FIELDS:
        val = fields.get(key)
        if val is None or (isinstance(val, float) and pd.isna(val)):
            continue
        val = str(val).strip()
        if val:
            parts.append(val)
    return "\n".join(parts)


def _parse_label(value) -> int | None:
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return None
    return _LABEL_MAP.get(str(value).strip().lower().replace(".0", ""))


def load_dataset(path: str | Path) -> tuple[pd.DataFrame, dict]:
    """Load + clean a labelled CSV. Returns (df[text, label], cleaning_stats)."""
    df = pd.read_csv(path, dtype=str, keep_default_na=True, on_bad_lines="skip")
    stats: dict = {"rows_loaded": int(len(df))}
    cols = {c.lower().strip(): c for c in df.columns}

    if "fraudulent" in cols:
        df = df.rename(columns={v: k for k, v in cols.items()})
        df[EMSCAD_TEXT_FIELDS] = df.reindex(columns=EMSCAD_TEXT_FIELDS).fillna("")
        raw = df.apply(lambda r: build_document(r.to_dict()), axis=1)
        labels = df["fraudulent"].map(_parse_label)
        stats["format"] = "emscad"
    elif "text" in cols and "label" in cols:
        raw = df[cols["text"]].fillna("")
        labels = df[cols["label"]].map(_parse_label)
        stats["format"] = "text_label"
    else:
        raise ValueError(
            "Unsupported CSV format. Expected EMSCAD columns (incl. 'fraudulent') "
            "or 'text' + 'label' columns."
        )

    out = pd.DataFrame({"text": raw.map(normalize_text), "label": labels})
    before = len(out)
    out = out.dropna(subset=["label"])
    stats["rows_missing_label"] = int(before - len(out))

    before = len(out)
    out = out[out["text"].str.len() >= 20]
    stats["rows_empty_or_too_short"] = int(before - len(out))

    # Exact duplicate texts would leak between train and test. Texts that appear with
    # conflicting labels are ambiguous and dropped entirely.
    conflicting = out.groupby("text")["label"].nunique()
    conflicting = set(conflicting[conflicting > 1].index)
    before = len(out)
    out = out[~out["text"].isin(conflicting)]
    stats["rows_conflicting_labels_removed"] = int(before - len(out))

    before = len(out)
    out = out.drop_duplicates(subset=["text"]).reset_index(drop=True)
    stats["duplicates_removed"] = int(before - len(out))

    out["label"] = out["label"].astype(int)
    stats["rows_after_cleaning"] = int(len(out))
    stats["class_counts"] = {
        "genuine": int((out["label"] == 0).sum()),
        "fraudulent": int((out["label"] == 1).sum()),
    }
    if out["label"].nunique() < 2:
        raise ValueError("Dataset must contain both fraudulent and genuine examples")
    return out, stats
