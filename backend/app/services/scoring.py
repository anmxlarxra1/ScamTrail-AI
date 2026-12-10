"""Transparent hybrid risk scoring.

    score = 100 * [ 1 - (1 - a * p_ml) * PRODUCT over categories c of (1 - w_c) ]

* p_ml  : fraud probability from the TF-IDF + Logistic Regression model (0..1)
* a     : ML weight (scoring_config.json, default 0.5), so the model alone can contribute
          at most 50 points
* w_c   : risk weight of the strongest rule fired in category c (payment, identity, salary...)

This is a "noisy-OR": each independent evidence source can raise the risk, the result can never
exceed 100, and several rules that detect the SAME kind of signal (e.g. registration fee and
security deposit are both 'payment') count once through the category maximum, which avoids
double-counting. Positive credibility signals are shown to the user but never reduce the score,
so that a scam cannot buy a lower score by adding a corporate-looking website.
"""
from __future__ import annotations

from collections import defaultdict

from app.services.rules_engine import Match


def risk_level(score: float, cfg: dict) -> str:
    levels = cfg.get("risk_levels", {"low_max": 29, "medium_max": 59})
    s = int(round(score))
    if s <= levels["low_max"]:
        return "LOW"
    if s <= levels["medium_max"]:
        return "MEDIUM"
    return "HIGH"


def compute_score(ml_probability: float | None, matches: list[Match], cfg: dict) -> dict:
    a = float(cfg.get("ml_weight", 0.5))
    categories: dict[str, float] = defaultdict(float)
    for m in matches:
        categories[m.category] = max(categories[m.category], m.risk_weight)

    remaining = 1.0
    ml_component = None
    if ml_probability is not None:
        ml_component = round(a * ml_probability * 100, 1)
        remaining *= 1 - a * ml_probability
    for w in categories.values():
        remaining *= 1 - w
    combined = (1 - remaining) * 100
    score = int(round(min(100.0, max(0.0, combined))))

    return {
        "risk_score": score,
        "risk_level": risk_level(score, cfg),
        "breakdown": {
            "formula": "score = 100 x [1 - (1 - ml_weight x p_ml) x PRODUCT_c(1 - w_c)]; w_c = strongest rule weight in category c",
            "ml_weight": a,
            "ml_component": ml_component,
            "category_components": {k: round(v * 100, 1) for k, v in sorted(categories.items(), key=lambda kv: -kv[1])},
            "combined_score": round(combined, 2),
        },
    }
