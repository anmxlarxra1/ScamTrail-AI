"""Re-evaluate the saved model on the held-out test split.

The split is reproduced deterministically (same cleaning, same seed, same stratification),
so the test rows are exactly those the model never saw during training.

    python evaluate_model.py
    python evaluate_model.py --dataset data/raw/fake_job_postings.csv
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

BACKEND = Path(__file__).resolve().parent
sys.path.insert(0, str(BACKEND))

import joblib  # noqa: E402

from app.ml.evaluation import compute_metrics  # noqa: E402
from app.ml.preprocessing import load_dataset  # noqa: E402
from app.ml.train import split_dataset  # noqa: E402


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--model", type=Path, default=BACKEND / "trained_models" / "fraud_model.joblib")
    p.add_argument("--dataset", type=Path, default=None)
    p.add_argument("--out", type=Path, default=BACKEND / "trained_models" / "evaluation_report.json")
    a = p.parse_args()

    if not a.model.exists():
        print("No trained model found. Run python train_model.py first.")
        return 1
    bundle = joblib.load(a.model)
    meta = bundle["metadata"]
    if a.dataset is None:
        name = meta.get("dataset_path", "fake_job_postings.csv")
        a.dataset = BACKEND / ("data/demo" if meta.get("is_synthetic") else "data/raw") / name
    if not a.dataset.exists():
        print(f"Dataset not found: {a.dataset}")
        return 1

    df, _ = load_dataset(a.dataset)
    _, X_test, _, y_test = split_dataset(df, seed=meta["random_seed"], test_size=meta["test_size"])
    proba = bundle["pipeline"].predict_proba(X_test)[:, 1]
    metrics = compute_metrics(y_test.to_numpy(), proba, threshold=meta.get("decision_threshold", 0.5))

    report = {"model_version": meta["model_version"], "dataset": str(a.dataset.name),
              "is_synthetic": meta.get("is_synthetic", False), "metrics": metrics}
    a.out.write_text(json.dumps(report, indent=2), encoding="utf-8")

    print(f"Model: {meta['model_version']}  |  Test rows: {metrics['n_samples']}")
    for k in ["accuracy", "precision", "recall", "f1_score", "roc_auc", "pr_auc"]:
        print(f"  {k:<10} {metrics[k]}")
    cm = metrics["confusion_matrix"]
    print(f"  TN={cm['true_negative']} FP={cm['false_positive']} FN={cm['false_negative']} TP={cm['true_positive']}")
    print(f"Report written to {a.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
