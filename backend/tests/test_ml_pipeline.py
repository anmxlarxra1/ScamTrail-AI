"""ML pipeline tests: preprocessing, leakage control and a reproducible demo training run."""
import json

import pandas as pd

from app.ml.preprocessing import load_dataset, normalize_text
from app.ml.train import train


def test_normalize_text_tokens():
    t = normalize_text("<b>Apply</b> at https://x.com or mail hr@x.com, pay ₹999, call +91 98765 43210")
    assert "urltoken" in t and "emailtoken" in t and "moneytoken" in t and "phonetoken" in t
    assert "<b>" not in t and t == t.lower()


def test_load_dataset_cleans_duplicates_and_missing(tmp_path):
    p = tmp_path / "d.csv"
    pd.DataFrame({
        "text": ["pay registration fee now to join today", "pay registration fee now to join today",
                 "software engineer role with interviews", None, "conflict text appearing twice here",
                 "conflict text appearing twice here"],
        "label": [1, 1, 0, 0, 1, 0],
    }).to_csv(p, index=False)
    df, stats = load_dataset(p)
    assert stats["duplicates_removed"] == 1
    assert stats["rows_conflicting_labels_removed"] == 2
    assert len(df) == 2 and set(df["label"]) == {0, 1}


def test_demo_training_is_reproducible(tmp_path):
    from pathlib import Path
    demo = Path(__file__).resolve().parents[1] / "data" / "demo" / "demo_training_synthetic.csv"
    r1 = train(demo, tmp_path / "a", "synthetic demo", is_synthetic=True, tune=False)
    r2 = train(demo, tmp_path / "b", "synthetic demo", is_synthetic=True, tune=False)
    assert r1["test_metrics"]["confusion_matrix"] == r2["test_metrics"]["confusion_matrix"]
    saved = json.loads((tmp_path / "a" / "metrics.json").read_text())
    assert saved["is_synthetic"] is True
    assert (tmp_path / "a" / "fraud_model.joblib").exists()
