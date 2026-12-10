"""Command-line prediction with the full hybrid engine (ML + rules).

    python predict.py "Pay Rs 999 registration fee to confirm your internship. WhatsApp only."
    python predict.py --file posting.txt
    python predict.py --ml-only "text..."
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

BACKEND = Path(__file__).resolve().parent
sys.path.insert(0, str(BACKEND))

from app.ml.predict import get_model  # noqa: E402
from app.schemas.analysis import AnalyzeRequest  # noqa: E402
from app.services.analyzer import analyze_posting  # noqa: E402


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("text", nargs="?", default=None)
    p.add_argument("--file", type=Path)
    p.add_argument("--ml-only", action="store_true")
    a = p.parse_args()
    text = a.file.read_text(encoding="utf-8") if a.file else a.text
    if not text:
        p.error("Provide posting text or --file")

    if a.ml_only:
        res = get_model().predict(text)
        print(json.dumps(res, indent=2) if res else "Model not available - train it first.")
        return 0

    result = analyze_posting(AnalyzeRequest(scan_type="quick", job_text=text, save=False))
    print(f"Risk score : {result.risk_score}/100 ({result.risk_level})")
    print(f"ML         : {result.prediction} (p={result.ml_probability})  model={result.model_version}")
    for ind in result.detected_indicators:
        print(f"  [{ind.severity}] {ind.rule_id} {ind.rule_name}: \"{ind.matched_text}\"")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
